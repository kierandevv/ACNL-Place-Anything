"""Compare synchronized player bone traces from two isolated Azahar runs."""
import argparse
from itertools import combinations
from math import dist
from pathlib import Path


def read_pose(path, first, count):
    """Read tick, room, then base, hands L/R and feet L/R in hundredths."""
    frames = {}
    room = None
    for line in path.read_text().splitlines():
        tick, scene, *values = map(int, line.split())
        if not first <= tick < first + count:
            continue
        if len(values) != 15 or tick in frames:
            raise ValueError(f"Invalid or duplicate pose at {tick}")
        if room is not None and room != scene:
            raise ValueError("Scene changed during motion")
        room = scene
        points = [values[i:i+3] for i in range(0, 15, 3)]
        # Pairwise distances remove camera rotation and translation. Keep
        # left and right distinct. This does not measure world alignment.
        frames[tick] = tuple(dist(a, b) / 100 for a, b in combinations(points, 2))
    if count < 1 or len(frames) != count:
        raise ValueError("Incomplete pose window")
    return [frames[t] for t in range(first, first + count)]


def compare(house, town):
    if not house or len(house) != len(town):
        raise ValueError("Expected two complete windows of equal length")
    return [max(abs(a - b) for a, b in zip(x, y)) for x, y in zip(house, town)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("house", type=Path)
    parser.add_argument("town", type=Path)
    parser.add_argument("house_tick", type=int)
    parser.add_argument("town_tick", type=int)
    parser.add_argument("frames", type=int)
    args = parser.parse_args()
    errors = compare(read_pose(args.house, args.house_tick, args.frames),
                     read_pose(args.town, args.town_tick, args.frames))
    print("frame,max_distance_difference")
    for frame, error in enumerate(errors, 1):
        print(f"{frame},{error:.3f}")


if __name__ == "__main__":
    main()
