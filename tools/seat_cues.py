"""Extract seat sound transitions from one isolated model trace."""
import argparse
import csv
import sys
from pathlib import Path


def transitions(lines, item):
    """Report changes of clip, cue or handle presence, ignoring pointer identity."""
    previous = None
    run = 0
    for number, line in enumerate(lines, 1):
        row = line.split()
        if not row or int(row[0], 16) != item:
            continue
        if len(row) != 35:
            raise ValueError(f"Expected 35 model fields at line {number}")
        action, clip, frame = map(int, row[3:6])
        if action not in (123, 124, 125, 126):
            previous = None
            continue
        if previous is None:
            run += 1
        cue = int(row[20], 16)
        live = int(row[21], 16) != 0
        current = action, clip, cue, live
        if current != previous:
            yield run, action, clip, frame, f"{cue:08X}", int(live)
        previous = current


def starts(rows, run):
    """A live handle spanning a clip boundary is still one sound."""
    active = None
    events = []
    for trial, action, clip, frame, cue, live in rows:
        if trial != run:
            continue
        if live and cue != active:
            events.append((action, clip, frame, cue))
        active = cue if live else None
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("item", type=lambda value: int(value, 16))
    parser.add_argument("--reference", type=Path, help="Compare sound starts to a house trace")
    parser.add_argument("--run", type=int, default=1, help="Trial number in both traces")
    args = parser.parse_args()
    with args.trace.open() as source:
        rows = list(transitions(source, args.item))
    if not rows:
        parser.error("No seat actions for that item")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("run", "action", "clip", "frame", "cue", "handle"))
    writer.writerows(rows)
    if args.reference:
        with args.reference.open() as source:
            expected = starts(transitions(source, args.item), args.run)
        actual = starts(rows, args.run)
        if not expected or actual != expected:
            parser.error(f"Trial {args.run} sound starts: expected {expected}, observed {actual}")


if __name__ == "__main__":
    main()
