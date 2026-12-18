"""Validate taps along each side of a multi-cell furniture footprint."""
import argparse
import csv
import sys
from pathlib import Path

import catalog
from compare_display import blocks
from compare_reach import ANGLES, position

SIZES = {1: (2, 1), 2: (2, 2), 3: (3, 2), 4: (3, 3)}
OFFSETS = (-10, 10, -22, 22, 0, -30, 30)
LARGE_OFFSETS = (0, -10, 10, -38, 38, -46, 46)


def contact(shape, test):
    width, height = SIZES[shape]
    side = test % 4
    offset = (LARGE_OFFSETS if width == 3 else OFFSETS)[test//4]
    if side >= 2 and height == 1:
        offset //= 2
    if side >= 2 and shape == 3 and abs(offset) > 30:
        offset += 16 if offset < 0 else -16
    x, z = 16*width+15, 16*height+15
    return ((offset, z), (offset, -z), (-x, offset), (x, offset))[side]


def relative(row, centre):
    # A turn or approach can switch the live pivot to the opposite end.
    dx, dz = position(row)
    return dx+row[6]-centre[0], dz+row[7]-centre[1]


def capture(rows, shape, origin):
    item = rows[0][0]
    if (len(rows) != 5980 or rows[0][2] != item or rows[-1][2] != item or rows[-1][9]):
        raise ValueError(f'Failed pocket transfer {item:04X}')
    width, height = SIZES[shape]
    centre = (origin[0]+(16 if width == 2 else 0), origin[1]-(height-1)*16)
    actor = rows[272][9]
    result = []
    for test in range(28):
        start = 272+200*test
        w = rows[start:start+155]
        goal = contact(shape, test)
        if relative(w[0], centre) != goal or w[0][5] != ANGLES[test % 4]:
            raise ValueError(f'Obstructed {item:04X} approach {test}')
        if w[0][4] != 12 or w[0][3] != 6:
            raise ValueError(f'Player busy before {item:04X} approach {test}')
        for i, row in enumerate(w):
            if (not actor or row[9] != actor or row[2] != 0x7ffe or row[12] != 2
                    or row[8] or row[15] != int(i < 5)):
                raise ValueError(f'Invalid {item:04X} sample {test} +{i}')
        result.append(w)
    return result, centre


def samples(paths, kinds, origin, repeat=()):
    cases = {}
    for path in paths:
        for rows in blocks(path.read_bytes()):
            item = rows[0][0]
            if item in repeat and item not in cases:
                # An explicitly identified invalid first attempt may be
                # replaced once. Never let missing repeats pass.
                cases[item] = None
                continue
            if cases.get(item) is not None or item not in kinds:
                raise ValueError(f'Duplicate or unrecognised item {item:04X}')
            cases[item] = capture(rows, kinds[item][1], origin)
    for item in repeat:
        if cases.get(item) is None:
            raise ValueError(f'Missing repeat {item:04X}')
    return cases


def report(house, town, kinds, output):
    if not house or house.keys() != town.keys():
        raise ValueError('Missing scene or item')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('item', 'kind', 'shape', 'house reaches', 'town reaches',
                     'house notes', 'town notes', 'clip differences', 'yaw differences',
                     'state differences', 'note onset differences', 'max position error'))
    failed = False
    for item in sorted(house):
        kind, shape = kinds[item]
        left, origin_a = house[item]
        right, origin_b = town[item]
        counts, notes = [], []
        for windows in (left, right):
            counts.append(sum(w[2][4] == 159 for w in windows))
            notes.append([(j, i) for j, w in enumerate(windows) for i, row in enumerate(w)
                          if kind == 45 and row[14] and (not i or not w[i-1][14])])
        pairs = [(x, y) for a, b in zip(left, right) for x, y in zip(a, b)]
        diffs = [sum(x[k] != y[k] for x, y in pairs) for k in (4, 5, 13)]
        onsets = len(set(notes[0]) ^ set(notes[1]))
        error = max(abs(u-v) for x, y in pairs
                    for u, v in zip(relative(x, origin_a), relative(y, origin_b)))
        writer.writerow((f'{item:04X}', kind, shape, *counts, *map(len, notes),
                         *diffs, onsets, f'{error:.6f}'))
        failed |= (not all(counts) or any(diffs) or onsets or error > .001
                   or (kind == 45 and not notes[0]))
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--house', nargs='+', type=Path, required=True)
    parser.add_argument('--town', nargs='+', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--repeat', action='append', default=[], type=lambda s: int(s, 16),
                        help='Discard the first attempt at this ID in both scenes and require a second')
    parser.add_argument('--require-large', action='store_true',
                        help='Require every six-cell and nine-cell candidate')
    args = parser.parse_args()
    data = args.catalog.read_bytes()
    kinds = {int(r[0], 16): (r[3], r[4]) for r in catalog.checklist(data, catalog.audit(data))
             if r[1] in ('candidate', 'large trial') and r[4] in SIZES}
    house = samples(args.house, kinds, (240, 368), args.repeat)
    town = samples(args.town, kinds, (1296, 1008), args.repeat)
    if args.require_large:
        missing = {item for item, (_, shape) in kinds.items() if shape >= 3} - house.keys()
        if missing:
            raise ValueError(f'Missing large model {min(missing):04X}')
    sys.exit(report(house, town, kinds, sys.stdout))
