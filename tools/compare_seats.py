"""Compare synchronized EUR WA seat samples. All time values use the guest clock."""
import argparse
from itertools import combinations, groupby
from math import dist, isfinite
from pathlib import Path
from struct import Struct

FRAME = Struct("<Q8I112f")
DUAL_FRAME = Struct("<Q8I112f2I")
HEADER = Struct("<4sI")
TICKS_PER_MS = 268123.48


def records(data):
    """Read legacy single-slot samples or length-delimited two-slot trials."""
    if not data.startswith(b"SAT2"):
        if not data or len(data) % FRAME.size:
            raise ValueError("Empty or partial seat trace")
        yield from FRAME.iter_unpack(data)
        return
    pos = 0
    while pos < len(data):
        if len(data) - pos < HEADER.size:
            raise ValueError("Truncated seat header")
        magic, count = HEADER.unpack_from(data, pos)
        pos += HEADER.size
        end = pos + count * DUAL_FRAME.size
        if magic != b"SAT2" or count not in range(1, 401) or end > len(data):
            raise ValueError("Invalid seat block")
        for i, row in enumerate(DUAL_FRAME.iter_unpack(memoryview(data)[pos:end])):
            if ((row[3], row[5]) == (123, 0)) != (i == 0):
                raise ValueError("Bad trial boundary")
            yield row
        pos = end


def trials(data, room):
    """Keep repeated uses separate and reject interrupted or mixed captures."""
    runs = []
    for row in records(data):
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
    """Follow each live cue across slots until it disappears or is replaced."""
    events = []
    active = {}
    for row in run:
        current = {row[i:i+2] for i in (6, 121) if i < len(row) and row[i+1]}
        for key in active.keys() - current:
            index, tick = active.pop(key)
            events[index] = (*events[index][:4], (row[0] - tick) / TICKS_PER_MS)
        for key in sorted(current - active.keys()):
            active[key] = len(events), row[0]
            events.append((key[0], *row[3:6], None))
    return events


def compare(house, town):
    if house and town and len(house[0]) != len(town[0]):
        raise ValueError("Use the same recorder version in both scenes")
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


def check_seated_cues(run):
    """Check the measured action 124 schedule, including matched omissions."""
    if len(run[0]) != 123:
        raise ValueError("Sound checks require two-slot recordings")
    last = max(r[5] for r in run if r[3] == 124)
    schedules = {
        0x2F8D: [(8, 0x100099C), (71, 0x100099D), (246, 0x100099E)],
        0x2E51: [(frame, 0x100090E) for frame in range(13, last+1, 24)],
        0x2C71: [(3, 0x100084C)],
        0x2B42: [(3, 0x100084B)],
    }
    item = run[0][2]
    expected = [(f, cue) for f, cue in schedules.get(item, []) if f <= last]
    if not expected or last > 275:
        raise ValueError("No reference for this seat or seated duration")
    actual = [(f, cue) for cue, action, _, f, _ in sounds(run) if action == 124]
    if actual != expected:
        raise ValueError(f"{item:04X} seated cues expected {expected}, observed {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("house", type=Path)
    parser.add_argument("town", type=Path)
    parser.add_argument("--check-cues", action="store_true",
                        help="Require matching starts and verify the measured seated schedule")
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
                if args.check_cues:
                    raise ValueError("Live handle starts differ")
                print("Live handle starts differ")
            if args.check_cues:
                check_seated_cues(a)
                check_seated_cues(b)
            for name, run in (("house", a), ("town", b)):
                for cue, action, clip, frame, ms in sounds(run):
                    duration = "open" if ms is None else f"{ms:.2f} ms"
                    print(name, f"{cue:08X}", action, clip, frame, duration)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
