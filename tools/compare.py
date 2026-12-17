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


def matched_cases(rows, result="different start"):
    """Keep the retest cohort tied to the frozen baseline IDs."""
    path = CASES.parents[2] / "docs/comparison.csv"
    with path.open(newline="", encoding="utf-8") as src:
        baseline = list(csv.DictReader(src))
    if [r["item"] for r in baseline] != [r["item"] for r in rows]:
        raise ValueError("Baseline order differs from manifest")
    return [i for i, r in enumerate(baseline) if r["result"] == result]


def motion_cases(rows):
    """The switch/trigger cohort omitted from the earlier clip review."""
    return sorted(matched_cases(rows) + matched_cases(rows, "same sampled transition"))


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
        elif r.get("status") == "ready" and event == "trace" and len(values) == 7:
            frame, act, clip, sound, live, note, state = values
            trace = r.setdefault("trace", [])
            if int(frame) <= (trace[-1][0] if trace else 0):
                raise ValueError(f"Out-of-order trace at {idx}")
            trace.append((int(frame), int(act), int(clip), int(sound, 16),
                          int(live), int(note), int(state)))
        elif r.get("status") == "ready" and event == "end" and len(values) == 7:
            state, cue, hits, action, changed, power, shade = values
            r.update(status="recorded", final=int(state), cue=int(cue, 16), live=int(hits)>0,
                     action=int(action), changed=int(changed), power=int(power), shade=int(shade))
        elif event in ("refused", "timeout", "busy", "misaligned") and r and not values:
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
        # 999 is the older pointer-only marker. New probes encode the menu byte.
        menus = [r["action"] if r["action"] >= 999 else None for r in (a, b)]
        if menus == [1061, 1061] and row["family"] == "regular dresser":
            return "same storage menu"
        if menus[0] != menus[1]:
            return "check menu"
        return "manual review"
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
    action = r["action"]
    marker = f"menu={action - 1000:02X}" if action > 1000 else f"action={action}"
    return (f"{r['initial']}>{r['final']} changed={r['changed']} "
            f"cue={r['cue']:X} handle={int(r['live'])} {marker}")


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


def matched_report(rows, forward, reverse, output):
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["item", "kind", "shape", "direction", "result", "indoor", "outdoor"])
    counts = Counter()
    for i in matched_cases(rows):
        row = rows[i]
        base = int(int(row["kind"]) in (8, 9, 10, 42))
        other = 3 if base else 1
        for direction, pair, start, end in (("forward", forward, base, other),
                                            ("reverse", reverse, other, base)):
            a, b = (scene.get(i, {}) for scene in pair)
            result = compare(row, a, b)
            if result != "incomplete":
                if any(r["initial"] != start for r in (a, b)):
                    result = "wrong start"
                elif any(r["final"] != end or not r["changed"] for r in (a, b)):
                    result = "check switch"
            counts[result] += 1
            writer.writerow([row["item"], row["kind"], row["shape"], direction,
                             result, summary(a), summary(b)])
    return counts


def review_summary(r):
    trace = r.get("trace", [])
    if not trace:
        return r.get("status", "missing"), "", "", ""
    clips, cues = [], []
    note = ""
    for frame, action, clip, sound, live, voice, state in trace:
        if not clips or clips[-1][1] != clip:
            clips.append((frame, clip))
        if sound not in (0, 0xffffffff) and (not cues or cues[-1] != sound):
            cues.append(sound)
        if voice and not note:
            note = str(frame)
    status = r["status"]
    if r.get("action", 0)>1000:
        status = f"menu {r['action'] - 1000:02X}"
    return (status, " ".join(f"{clip}@{frame}" for frame, clip in clips),
            " ".join(f"{cue:X}" for cue in cues), note)


def review_report(rows, inside, outside, output, motion=False):
    writer = csv.writer(output, lineterminator="\n")
    fields = ["status", "clip@update", "cue", "note onset"]
    writer.writerow(["item", "kind", "shape", "family",
                     *(f"{scene} {field}" for scene in ("house", "town") for field in fields)])
    for i in (motion_cases(rows) if motion else matched_cases(rows, "manual review")):
        row = rows[i]
        writer.writerow([row["item"], row["kind"], row["shape"], row["family"],
                         *review_summary(inside.get(i, {})), *review_summary(outside.get(i, {}))])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inside", type=Path)
    parser.add_argument("outside", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--review", action="store_true")
    group.add_argument("--motion", action="store_true")
    parser.add_argument("--reverse", type=Path, nargs=2, metavar=("INSIDE", "OUTSIDE"))
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--more-inside", type=Path, action="append", default=[])
    parser.add_argument("--more-outside", type=Path, action="append", default=[])
    parser.add_argument("--follow-inside", type=Path, action="append", default=[])
    parser.add_argument("--follow-outside", type=Path, action="append", default=[])
    args = parser.parse_args()
    rows = cases()
    if args.catalog:
        validate(rows, args.catalog.read_bytes())
    if args.review or args.motion:
        if args.reverse or args.follow_inside or args.follow_outside:
            parser.error("Use separate logs for review")
        rows = follow_up(rows)
    inside = collect([args.inside, *args.more_inside], rows)
    outside = collect([args.outside, *args.more_outside], rows)
    if args.review or args.motion:
        review_report(rows, inside, outside, sys.stdout, args.motion)
        return
    if args.reverse:
        if args.follow_inside or args.follow_outside:
            parser.error("Use separate logs for matched and follow-up passes")
        reverse = [collect([path], rows) for path in args.reverse]
        counts = matched_report(rows, (inside, outside), reverse, sys.stdout)
        print(dict(counts), file=sys.stderr)
        return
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
