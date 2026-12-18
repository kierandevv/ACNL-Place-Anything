"""Compare four-sided, two-tap single-cell furniture captures."""
import argparse
import csv
import math
from pathlib import Path
import struct
import sys

import catalog
from compare_display import blocks

SIDES = ('front', 'back', 'left', 'right')
ANGLES = (32768, 0, 16384, 49152)
KINDS = (1, 2, 3, 4, 6, 7, 8, 9, 10, 41, 42, 45, 46, 48, 57, 58, 59, 60, 61, 63)


def position(row):
    x, z = struct.unpack('<ff', struct.pack('<II', *row[10:12]))
    dx, dz = x - row[6], z - row[7]
    if not math.isfinite(dx) or not math.isfinite(dz):
        raise ValueError('Invalid position')
    return dx, dz


def capture(rows, offset):
    item = rows[0][0]
    if len(rows) != 2060 or rows[0][2] != item or rows[-1][2] != item or rows[-1][9]:
        raise ValueError(f'Incomplete placement or pickup {item:04X}')
    actor = rows[272][9]
    pivot = rows[272][6:8]
    windows = []
    for side, angle in enumerate(ANGLES):
        start = 272 + 420*side
        window = rows[start:start+378]
        expected = ((offset, 31), (offset, -31), (-31, offset), (31, offset))[side]
        if position(window[0]) != expected or window[0][5] != angle:
            raise ValueError(f'Obstructed approach {item:04X} {SIDES[side]}')
        for i, row in enumerate(window):
            if (not actor or actor != row[9] or row[12] != 2 or row[6:8] != pivot or
                    row[2] != 0x7ffe or row[8] or row[15] != int(i < 5 or 190 <= i < 195)):
                raise ValueError(f'Invalid trial {item:04X} {SIDES[side]} +{i}')
        if any(window[i][4] != 159 for i in (2, 192)):
            raise ValueError(f'Missing reach {item:04X} {SIDES[side]}')
        windows.append(window)
    return windows


def samples(paths, offset):
    result = {}
    for path in paths:
        for rows in blocks(path.read_bytes()):
            item = rows[0][0]
            if item in result:
                raise ValueError(f'Duplicate item {item:04X}')
            result[item] = capture(rows, offset)
    return result


def report(house, town, items, indoor, output, require_front=False):
    kinds = {int(r[0], 16): r[3] for r in catalog.checklist(items, catalog.audit(items))
             if r[1] in ('candidate', 'large trial') and r[4] == 0 and r[3] in KINDS}
    if not house or house.keys() != town.keys() or not house.keys() <= kinds.keys():
        raise ValueError('Expected the same single-cell models in each scene')
    if require_front:
        expected = {i for i in kinds if indoor[5*(i-0x2000)+4] & 8}
        missing = sorted(expected - house.keys())
        if missing:
            raise ValueError(f'Missing front-only model {missing[0]:04X}')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('item', 'kind', 'front only', 'house responses', 'town responses',
                     'clip differences', 'yaw differences', 'state differences',
                     'note lifetime differences', 'max position error'))
    failed = False
    for item in sorted(house):
        kind = kinds[item]
        front_only = bool(indoor[5*(item-0x2000)+4] & 8)
        # Instruments expose a live note instead of a switch state.
        col = 14 if kind == 45 else 13
        responses = []
        for windows in (house[item], town[item]):
            responses.append(''.join(side[0] if any(row[col] != w[0][col] for row in w)
                                     else '-' for side, w in zip(SIDES, windows)))
            if kind == 45:
                for i, window in enumerate(windows):
                    starts = [j for j, row in enumerate(window)
                              if row[col] and (not j or not window[j-1][col])]
                    if starts != ([] if i and front_only else [1, 191]):
                        raise ValueError(f'Unexpected instrument trigger {item:04X} {SIDES[i]}')
        pairs = [(x, y) for a, b in zip(house[item], town[item]) for x, y in zip(a, b)]
        clips, yaw, states = [sum(x[j] != y[j] for x, y in pairs) for j in (4, 5, col)]
        # Sample lifetimes depend on mixer scheduling. Both note starts
        # were checked above. Keep their lifetime difference visible.
        note_diff = states if kind == 45 else 0
        if kind == 45:
            states = 0
        error = max(abs(a-b) for x, y in pairs for a, b in zip(position(x), position(y)))
        writer.writerow((f'{item:04X}', kind, int(front_only), *responses, clips, yaw,
                         states, note_diff, f'{error:.6f}'))
        failed |= bool(clips or yaw or states or error > .001)
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--house', nargs='+', type=Path, required=True)
    parser.add_argument('--town', nargs='+', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--indoor', type=Path, required=True)
    parser.add_argument('--require-front', action='store_true')
    parser.add_argument('--offset', type=int, default=6)
    args = parser.parse_args()
    sys.exit(report(samples(args.house, args.offset), samples(args.town, args.offset),
                    args.catalog.read_bytes(), args.indoor.read_bytes(), sys.stdout, args.require_front))
