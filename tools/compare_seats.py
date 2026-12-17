"""Compare synchronized EUR WA seat samples. All time values use the guest clock."""
import argparse
from itertools import combinations, groupby
from math import dist, isfinite
from pathlib import Path
from struct import Struct

FRAME = Struct("<Q8I112f")
TICKS_PER_MS = 268123.48


def trials(data, room):
    """Keep repeated uses separate and reject interrupted or mixed captures."""
    if not data or len(data) % FRAME.size:
        raise ValueError("Empty or partial seat trace")
    runs = []
    for row in FRAME.iter_unpack(data):
        tick, scene, item, action, clip, frame, cue, handle, count = row[:9]
        if scene != room or count > 8 or not all(map(isfinite, row[9:])):
            raise ValueError("Unexpected scene, joint count or invalid transform")
        if not count and item != 0x2E51:
            raise ValueError("No skeletal motion data")
        if (action, frame) == (123, 0):
            runs.append([])
        if not runs:
            raise ValueError("Missing seat entry")
        run = runs[-1]
        if run and (tick <= run[-1][0] or item != run[-1][2] or count != run[-1][8]):
            raise ValueError("Non-monotonic clock or changed model")
        run.append(row)
    for run in runs:
        if [k for k, _ in groupby(run, lambda r: r[3])] != [123, 124, 125, 126]:
            raise ValueError("Incomplete seat action sequence")
        for _, rows in groupby(run, lambda r: r[3]):
            for i, row in enumerate(rows):
                if row[5] != i:
                    raise ValueError("Missing or duplicate action frame")
    return runs


def pose(row):
    points = [row[i:i+3] for i in range(106, 121, 3)]
    return [dist(a, b) for a, b in combinations(points, 2)]


def movement(row, origin):
    """Remove the fixed scene rotation using the first root basis."""
    for j in range(row[8]):
        base = 10 + 12*j
        for col in range(4):
            for axis in range(3):
                yield sum(origin[10 + 4*k + axis] *
                          (row[base + 4*k + col] - origin[base + 4*k + col])
                          for k in range(3))


def sounds(run):
    """Track the first slot only. A replacement can occur without a null sample."""
    events = []
    start = 0
    for (cue, handle), rows in groupby(run, lambda r: r[6:8]):
        end = start + len(list(rows))
        if handle:
            ms = None if end == len(run) else (run[end][0] - run[start][0]) / TICKS_PER_MS
            events.append((cue, *run[start][3:6], ms))
        start = end
    return events


def compare(house, town):
    if len(house) != len(town) or not house:
        raise ValueError("Different trial lengths")
    pose_error = translation = rotation = phase = 0
    for a, b in zip(house, town):
        if a[2:6] != b[2:6] or a[8] != b[8]:
            raise ValueError("Item, action, clip, frame or joint count differs")
        pose_error = max(pose_error, *(abs(x-y) for x, y in zip(pose(a), pose(b))))
        phase = max(phase, abs(a[9]-b[9]))
        if a[3] == 124:
            for i, (x, y) in enumerate(zip(movement(a, house[0]), movement(b, town[0]))):
                if i % 12 >= 9:
                    translation = max(translation, abs(x-y))
                else:
                    rotation = max(rotation, abs(x-y))
    return pose_error, phase, translation, rotation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("house", type=Path)
    parser.add_argument("town", type=Path)
    args = parser.parse_args()
    try:
        inside = trials(args.house.read_bytes(), 3)
        outside = trials(args.town.read_bytes(), 0)
        if len(inside) != len(outside):
            raise ValueError("Different trial counts")
        for i, (a, b) in enumerate(zip(inside, outside), 1):
            print(f"Trial {i} item {a[0][2]:04X}, {a[0][8]} sampled chair joints")
            errors = compare(a, b)
            print(f"Peak pose error {errors[0]:.6f}, phase error {errors[1]:.6f}")
            if a[0][8]:
                print(f"Peak translation component error {errors[2]:.6f}, "
                      f"rotation component error {errors[3]:.6f}")
            else:
                print("No skeletal joints sampled")
            if [e[:4] for e in sounds(a)] != [e[:4] for e in sounds(b)]:
                print("Live handle starts differ")
            for name, run in (("house", a), ("town", b)):
                for cue, action, clip, frame, ms in sounds(run):
                    duration = "open" if ms is None else f"{ms:.2f} ms"
                    print(name, f"{cue:08X}", action, clip, frame, duration)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
