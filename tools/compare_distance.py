"""Compare paired reach boundaries with a fixed set of starting positions."""
import argparse
import csv
from pathlib import Path
import sys

from compare_display import blocks
from compare_reach import position

LATERAL = (0, .25, .5, 6, 14, -14, 14.01, -14.01, 15, -15)
DEPTH = (28, 31, 31.01, 31.18, 31.24, 31.25, 31.31, 31.32,
         31.5, 31.99, 32, 32.01, 32.5, 33, 36, 47)


def trials(path, item, polls, town):
    batches = list(blocks(path.read_bytes()))
    if len(batches) != 1 or len(batches[0]) != 29180:
        raise ValueError('Expected one full distance grid')
    rows = batches[0]
    if rows[0][0] != item or rows[0][2] != item or rows[-1][2] != item or rows[-1][9]:
        raise ValueError('Wrong item or failed pickup')
    result = {}
    actor = rows[272][9]
    pivot = rows[272][6:8]
    for i, depth in enumerate(DEPTH):
        for j, side in enumerate(LATERAL):
            first = 272 + 180*(i*len(LATERAL)+j)
            window = rows[first:first+140]
            x, z = position(window[0])
            # Town collision resolves the 28-unit setup before input.
            if abs(x-side) > .001 or abs(z-(max(31, depth) if town else depth)) > .001:
                raise ValueError(f'Blocked approach at {side}, {depth}')
            for tick, row in enumerate(window):
                if (not actor or actor != row[9] or row[6:8] != pivot or row[12] != 2
                        or row[8] or row[2] != 0x7ffe or row[15] != int(tick < polls)):
                    raise ValueError(f'Invalid grid sample at {side}, {depth} +{tick}')
            if window[0][13] or window[0][4] != 12 or window[0][5] != 32768:
                raise ValueError(f'Previous action still active at {side}, {depth}')
            result[side, depth] = window
    return result


def outcome(window):
    if any(row[13] for row in window):
        return 'use'
    if any(row[4] == 159 for row in window):
        return 'reach'
    return 'idle'


def report(house, town, output):
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('lateral', 'depth', 'house', 'town', 'clip differences',
                     'yaw differences', 'state differences', 'max position error'))
    failed = False
    for (side, depth), a in house.items():
        b = town[side, depth]
        diffs = [sum(x[j] != y[j] for x, y in zip(a, b)) for j in (4, 5, 13)]
        # Exclude the initial collision correction from the motion comparison.
        error = max(abs(p-q) for x, y in zip(a[1:], b[1:])
                    for p, q in zip(position(x), position(y)))
        writer.writerow((side, depth, outcome(a), outcome(b), *diffs, f'{error:.6f}'))
        failed |= any(diffs) or error > .001
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('house', type=Path)
    parser.add_argument('town', type=Path)
    parser.add_argument('--long', action='store_true')
    args = parser.parse_args()
    item, polls = (0x2b39, 9) if args.long else (0x2b22, 5)
    sys.exit(report(trials(args.house, item, polls, False), trials(args.town, item, polls, True),
                    sys.stdout))
