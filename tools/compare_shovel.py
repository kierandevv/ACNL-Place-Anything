"""Check shovel aim with furniture present and after pickup on EUR WA."""
import argparse
from collections import Counter
from pathlib import Path

from compare_eject import read


def outcome(rows):
    first, second = rows[32], rows[152]
    if (rows[239][3] != 6 or any(rows[t][15] != 1 or not rows[t][14] & 1 for t in (20, 140))
            or second[3] != (82 if first[3] == 79 else first[3])):
        raise ValueError('Missing input, repeat or idle')
    if first[3] == 79 and first[8] & 65535 != second[8] & 65535:
        raise ValueError('Dig and fill targeted different ground')
    return first[3]


def sweep(dirs, run):
    logs = [read(folder/f'Pa{run}.bin', 14800) for folder in dirs]
    for k, item in enumerate((0x2b23, 0x30c8) if run == 1336 else (0x2b14, 0x2b22)):
        test, control = logs[k], logs[k+2]
        mask = test[250][11] if run == 1336 else 16
        if (test[0][0] != item or control[0][0] != item or not test[250][9] or not control[250][9]
                or any(r[9] != test[250][9] for r in test[400:]) or any(r[9] for r in control[400:])):
            raise ValueError(f'{item:04X} incorrect control')
        if run == 1336 and (mask.bit_count() != (2, 4)[k] or control[250][11] != mask):
            raise ValueError('Unexpected multi-cell footprint')
        counts = Counter()
        for j in range(60):
            start = 400+240*j
            a, b = [rows[start:start+240] for rows in (test, control)]
            # A conversation interrupted the empty-tile control after
            # the first dig at index 55. The other empty control ran
            # the same positions with the same shovel after pickup.
            if run == 1335 and k == 0 and j >= 55:
                if any(r[9] for r in logs[3][start:start+240]):
                    raise ValueError('Alternate control has furniture')
                b = logs[3][start:start+240]
            if a[20][5:8] != b[20][5:8]:
                raise ValueError(f'{item:04X} different position or yaw at {j}')
            if outcome(b) != 79:
                raise ValueError('Expected native dig on clear ground')
            x, z = b[32][8] & 255, b[32][8] >> 8 & 255
            occupied = 39 <= x <= 41 and 29 <= z <= 31 and bool(mask & (1 << (x-39+3*(z-29))))
            action = outcome(a)
            if action == 79 and a[32][8] & 65535 != b[32][8] & 65535:
                raise ValueError(f'{item:04X} moved shovel target at {j}')
            hole = any(r[12] if run == 1336 else r[2] != 0x7ffe for r in a)
            if hole != (occupied and action == 79):
                raise ValueError(f'{item:04X} ground disagreement at {j}')
            counts['hole' if hole else 'blocked' if occupied else 'clear' if action == 79 else 'reach'] += 1
        if counts['hole'] != (22 if run == 1334 and not k else 0):
            raise ValueError(f'{item:04X} unexpected occupied dig count')
        print(f'R{run} {item:04X} {dict(counts)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs=4, help='U V Y Z trace directories')
    args = parser.parse_args()
    for run in (1333, 1334, 1335, 1336):
        sweep(args.folders, run)


if __name__ == '__main__':
    main()
