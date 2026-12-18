"""Compare Y pickup eligibility and animation across the mirrored near-cell grid."""
import argparse
import csv
from pathlib import Path
import sys

from compare_display import blocks
from compare_drag import value

GRID = ((0, 31, 32768), (16, 31, 32768), (24, 31, 32768), (32, 31, 32768),
        (36, 31, 32768), (37, 31, 32768), (46, 31, 32768), (32, 35, 32768),
        (32, 36, 32768), (16, 44, 32768), (16, 46, 32768), (0, 47, 32768),
        (0, 48, 32768), (0, 49, 32768), (0, 63, 32768), (22, 22, 32768),
        (30, 30, 32768), (34, 34, 32768), (0, 31, 24576), (0, 31, 40960))


def capture(rows, approach, sign, *, contact=None):
    x, z, yaw = approach
    item = 0x2a6c
    if (len(rows) != 500 or rows[0][0] != item or rows[0][2] != item or
            rows[-1][2] != item or rows[-1][9]):
        raise ValueError('Incomplete pocket transfer')
    start = rows[272]
    actor = start[9]
    if not actor or start[2] != 0x7ffe or start[4] != 12 or start[5] != yaw or start[12] != 2:
        raise ValueError('Invalid placement or busy player')
    window = rows[272:372]
    dx, dz = (value(start[10])-value(start[6]), value(start[11])-value(start[7]))
    if (value(rows[260][10])-value(start[6]), value(rows[260][11])-value(start[7])) != (sign*x, z):
        raise ValueError('Wrong initial approach')
    if contact is not None:
        if (dx, dz) != contact:
            raise ValueError("Unexpected collision correction")
    elif (x, z) != (22, 22) and (dx, dz) != (sign*x, z):
        raise ValueError('Obstructed approach')
    hit = window[-1][2] == item
    for t, r in enumerate(window):
        clip = 37 if hit and 2 <= t < 28 else 12
        phase = 6 if hit and 1 <= t < 8 else 0 if hit and t >= 8 else 2
        if (r[15] != (2048 if t < 4 else 0) or r[8] or r[3] == 42 or
                r[9] != (actor if phase else 0) or r[12] != phase or r[4] != clip or
                r[2] != (item if hit and t else 0x7ffe)):
            raise ValueError(f'Unexpected pickup state at {approach} +{t}')
    return hit, dx, dz


def report(house, town, output):
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('start x', 'start z', 'yaw', 'house x', 'house z', 'town x', 'town z',
                     'house pickup', 'town pickup', 'yaw differences'))
    failed = False
    for sign, left, right in zip((1, -1), house, town, strict=True):
        for approach, a, b in zip(GRID, blocks(left.read_bytes()), blocks(right.read_bytes()), strict=True):
            h, hx, hz = capture(a, approach, sign)
            t, tx, tz = capture(b, approach, sign)
            x, z, yaw = approach
            turns = sum(r[5] != s[5] for r, s in zip(a[272:372], b[272:372]))
            writer.writerow((sign*x, z, yaw, hx, hz, round(tx, 4), round(tz, 4), int(h), int(t), turns))
            failed |= h != t or turns != 0
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for scene in ('house', 'town'):
        parser.add_argument('--'+scene, nargs=2, required=True, type=Path, metavar=('EAST', 'WEST'))
    args = parser.parse_args()
    sys.exit(report(args.house, args.town, sys.stdout))
