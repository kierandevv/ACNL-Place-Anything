"""Pair isolated EUR WA lab samples. A matching trace is not a parity test."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import sys

import catalog

CASES = Path(__file__).with_name("comparison") / "cases.csv"
# These classes have a known state byte in the instrumented actor.
SWITCH = {2, 3, 4, 5, 6, 7, 8, 9, 10, 41, 42, 51, 61, 63}


def cases(path=CASES):
    with path.open(newline="", encoding="utf-8") as src:
        rows = list(csv.DictReader(src))
    groups = set()
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in ("kind", "shape", "family", "surface"))
        if key in groups or row["item"] in seen or row["input"] not in ("tap", "idle"):
            raise ValueError(f"Invalid or duplicate case {row}")
        if not catalog.FIRST <= int(row["item"], 16) <= catalog.LAST:
            raise ValueError("Invalid furniture ID")
        groups.add(key)
        seen.add(row["item"])
    return rows


def validate(rows, data):
    details = list(catalog.checklist(data, catalog.audit(data)))
    groups = {r[0]: r[3:] for r in details if r[1] in ("candidate", "large trial")}
    for row in rows:
        key = int(row["kind"]), int(row["shape"]), row["family"], row["surface"]
        if groups.get(row["item"]) != key:
            raise ValueError(f"Catalog drift at {row['item']}")


def read_log(lines, rows):
    """Only pair a ready and end within one attempt. Last attempt wins."""
    result = {}
    for line in lines:
        if not line.strip():
            continue
        idx, item, kind, shape, tap, event, *values = line.split()
        i = int(idx)
        if not 0 <= i < len(rows):
            raise ValueError("Case outside manifest")
        row = rows[i]
        if [item, kind, shape, tap] != [row["item"], row["kind"], row["shape"],
                                        str(int(row["input"] != "idle"))]:
            raise ValueError(f"Wrong case at {idx}")
        if event == "begin" and not values:
            result[i] = {"status": "started"}
            continue
        r = result.get(i, {})
        if r.get("status") == "started" and event == "ready" and len(values) == 10:
            state, vt, method, cue, live, x, z, yaw, ax, az = values
            r.update(status="ready", initial=int(state), initial_cue=int(cue, 16),
                     position=f"{x},{z}/{yaw}/{ax},{az}", initial_live=int(live))
        elif r.get("status") == "ready" and event == "end" and len(values) == 7:
            state, cue, hits, action, changed, power, shade = values
            r.update(status="recorded", final=int(state), cue=int(cue, 16), live=int(hits)>0,
                     action=int(action), changed=int(changed), power=int(power), shade=int(shade))
        elif event in ("refused", "timeout", "busy") and r and not values:
            r["status"] = event
        else:
            raise ValueError(f"Unexpected event at {idx}: {event}")
    return result


def compare(row, a, b):
    if any(r.get("status") != "recorded" for r in (a, b)):
        return "incomplete"
    if row["input"] == "idle":
        return "idle only"
    if row["input"] == "tap/cancel":
        return "check menu" if (a["action"] == 999) != (b["action"] == 999) else "manual review"
    kind = int(row["kind"])
    if kind in SWITCH:
        if a["initial"] != b["initial"]:
            return "different start"
        if (a["changed"], a["final"]) != (b["changed"], b["final"]):
            return "check switch"
    if a["cue"] != b["cue"]:
        return "check cue"
    if a["live"] != b["live"]:
        return "check handle"
    if kind not in SWITCH:
        return "manual review"
    if not a["changed"]:
        return "no transition"
    return "same sampled transition"


def summary(r):
    if r.get("status") != "recorded":
        return r.get("status", "missing")
    return (f"{r['initial']}>{r['final']} changed={r['changed']} "
            f"cue={r['cue']:X} handle={int(r['live'])} action={r['action']}")


def report(rows, inside, outside, output):
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([*rows[0], "result", "indoor", "outdoor"])
    counts = Counter()
    for i, row in enumerate(rows):
        a, b = inside.get(i, {}), outside.get(i, {})
        result = compare(row, a, b)
        counts[result] += 1
        writer.writerow([*row.values(), result, summary(a), summary(b)])
    return counts


def follow_up(rows):
    return [dict(r, input="tap/cancel" if r["input"] == "idle" else "tap") for r in rows]


def collect(paths, rows):
    samples = {}
    for path in paths:
        with path.open(encoding="utf-8") as src:
            samples.update(read_log(src, rows))
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inside", type=Path)
    parser.add_argument("outside", type=Path)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--more-inside", type=Path, action="append", default=[])
    parser.add_argument("--more-outside", type=Path, action="append", default=[])
    parser.add_argument("--follow-inside", type=Path, action="append", default=[])
    parser.add_argument("--follow-outside", type=Path, action="append", default=[])
    args = parser.parse_args()
    rows = cases()
    if args.catalog:
        validate(rows, args.catalog.read_bytes())
    inside = collect([args.inside, *args.more_inside], rows)
    outside = collect([args.outside, *args.more_outside], rows)
    if args.follow_inside or args.follow_outside:
        rows = follow_up(rows)
        for samples, logs in ((inside, args.follow_inside), (outside, args.follow_outside)):
            follow = collect(logs, rows)
            for i, row in enumerate(rows):
                if row["input"] == "tap/cancel":
                    samples[i] = follow.get(i, {})
    counts = report(rows, inside, outside, sys.stdout)
    print(dict(counts), file=sys.stderr)


if __name__ == "__main__":
    main()
