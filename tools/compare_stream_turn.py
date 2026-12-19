"""Measure independent tabletop turns, two stream cycles, use and pickup."""
import argparse
from pathlib import Path

from compare_rect_turn import compare, point
from compare_turn_pickup import read

ITEMS = (0x2d31, 0x2df7, 0x2a96, 0x2e37, 0x2e63,
         0x30a6, 0x30c6, 0x2ba9, 0x2c92, 0x2b0d,
         0x2ba8, 0x2c8f, 0x2e73, 0x30be, 0x2a95,
         0x2c4a, 0x2c4b, 0x2c4c, 0x2c4d, 0x2e96)
STARTS = (540, 1590, 1840, 2090)
SINGLE = (0x2f28, 0x2c46, 0x2c11, 0x2b3c, 0x2c7e, 0x2c29, 0x2c2a, 0x2b81)
SIZE = 4100


def trial(house, town, column, item):
    single = item in SINGLE
    support = 0x29e5 if single else 0x29f0
    direction = 1 if column % 2 == 0 else -1
    end = 'single' if single else 'inner' if column < 2 else 'outer'
    for rows in (house, town):
        if (any(r[0] != support for r in rows[:260]) or any(r[0] != item for r in rows[260:])
                or rows[259][2] != 0x7ffe or rows[260][2] != item):
            raise ValueError('Wrong Display sequence')
        if (rows[3754][2] != item or rows[3752][4] != 166 or rows[3761][9]
                or rows[3932][4] != 37 or rows[-1][2] != support or rows[-1][13]):
            raise ValueError('Pickup or ownership mismatch')
    peak = max(compare(house, town, direction, end, starts=STARTS))
    for away, back, ready, turn in ((700, 1100, 1570, direction & 3), (2250, 2650, 3060, 0)):
        if any(r[9] or r[13] for r in town[away+200:back]):
            raise ValueError(f'Actors remained loaded at {away}')
        if any(not r[9] or not r[13] for r in house[away:ready]):
            raise ValueError('Indoor reference lost an actor')
        before = town[away-1]
        for r in town[ready:ready+20]:
            if (not r[9] or not r[13] or r[11] or r[12] != 2 or r[14] != turn << 14
                    or point(r, True) != point(before, True) or abs(point(r)-point(before)) > .0001):
                raise ValueError(f'Pose after return at {ready}')
            if r[3] != before[3]:
                raise ValueError(f'Changed state at {ready} from {before[3]} to {r[3]}')
    stereo = item in ITEMS[14:] or item == 0x2c46
    for t in range(3060, SIZE):
        h, a = house[t], town[t]
        # The room uses native menu 0x62. Town owns a separate selector.
        # Check each signal at its measured times, including the different
        # exit markers. Neither signal gives the first visible indoor frame.
        native = 98 if stereo and 3099 <= t < 3335 else 0
        panel = 0
        if stereo and 3096 <= t < 3336:
            panel = 256 if t < 3116 else 768
        if (h[5], a[5]) != (native, panel):
            raise ValueError(f'Selector timing at {t}')
        if any(h[k] != a[k] for k in (2, 3, 4, 11, 12, 14, 15)):
            raise ValueError(f'Use or pickup mismatch at {t}')
    return peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--run', type=int, required=True)
    parser.add_argument('--single', action='store_true', help='One-cell support and upper item')
    args = parser.parse_args()
    items = SINGLE if args.single else ITEMS
    errors = []
    for col in range(4):
        logs = [read(p/f'Pa{args.run}.bin', SIZE*(len(items)//4)) for p in args.profiles[2*col:2*col+2]]
        for i, item in enumerate(items[col::4]):
            a, b = (log[i*SIZE:(i+1)*SIZE] for log in logs)
            try:
                peak = trial(a, b, col, item)
                print(f'{item:04X} peak {peak:.8f}')
            except ValueError as error:
                errors.append(f'{item:04X} {error}')
    if errors:
        raise ValueError(', '.join(errors))


if __name__ == '__main__':
    main()
