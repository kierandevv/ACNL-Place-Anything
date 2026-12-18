"""Check the four off-centre drag sequences of paired movement captures."""
import argparse
import csv
import math
from pathlib import Path
import struct
import sys

import catalog
from compare_display import blocks

# Direction held, initial animation, furniture state, final furniture yaw.
MOVES = ((0x40000000, 162, 4, 0), (0x80000000, 160, 5, 0),
         (0x20000000, 165, 3, 0xc000), (0x10000000, 164, 3, 0))


END_CONTACT = {1: (10, 31), 2: (26, 47), 3: (26, 47), 4: (42, 63)}


def value(word):
    number = struct.unpack('<f', struct.pack('<I', word))[0]
    if not math.isfinite(number):
        raise ValueError('Invalid coordinate')
    return number


def capture(path, end=None, shapes=None):
    return capture_rows(blocks(path.read_bytes()), end, shapes)


def capture_rows(batches, end, shapes):
    result = {}
    for rows in batches:
        item = rows[0][0]
        if (item in result or len(rows) != 1340 or rows[0][2] != item or
                rows[-1][2] != item or rows[-1][9]):
            raise ValueError(f'Duplicate, partial or failed pickup for {item:04X}')
        actor = rows[272][9]
        x, z = map(value, rows[272][6:8])
        offset = value(rows[272][10])-x
        moves, depth = MOVES, 31
        if end:
            shape = shapes.get(item)
            # Distances from the live pivot. On a 3x2 model the pivot
            # switches to the nearer end, 16 units from the centre.
            if shape not in END_CONTACT:
                raise ValueError(f'Expected a multi-cell model {item:04X}')
            lateral, depth = END_CONTACT[shape]
            if offset != lateral*(-1 if end == 'west' else 1):
                raise ValueError(f'Unexpected approach end {item:04X}')
            if end == 'west':
                moves = MOVES[:2] + ((0x10000000, 164, 3, 0x4000), (0x20000000, 165, 3, 0))
        windows = []
        for i, (stick, clip, state, yaw) in enumerate(moves):
            start = 272 + i*240
            w = rows[start:start+215]
            if (any((r[3], r[4]) != (6, 12) or r[12] != 2 for r in (w[0], w[-1])) or
                    w[0][5] != 0x8000 or any(r[3] == 42 for r in w)):
                raise ValueError(f'Busy or interrupted player at {item:04X} movement {i}')
            if ((not end and abs(offset) != 10) or value(w[0][10])-x != offset or
                    value(w[0][11])-z != (depth-32 if i == 1 else depth)):
                raise ValueError(f'Obstructed approach for {item:04X} movement {i}')
            for j, r in enumerate(w):
                held = int(j < 74 or (i >= 2 and 100 <= j < 105))
                if 25 <= j < 34:
                    held |= stick
                if not actor or r[9] != actor or r[2] != 0x7ffe or r[8] or r[15] != held:
                    raise ValueError(f'Invalid input or actor at {item:04X} movement {i} +{j}')
            if (w[27][4] != clip or w[32][12] != state or w[-1][14] != yaw or
                    value(w[-1][6]) != x or value(w[-1][7]) != z-(32 if i == 0 else 0)):
                raise ValueError(f'Failed movement {i} for {item:04X}')
            windows.append(w)
        result[item] = windows
    return result


def report(house, town, output):
    if not house or house.keys() != town.keys():
        raise ValueError('Missing paired model')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('item', 'clip differences', 'player yaw differences', 'actor phase differences',
                     'switch differences', 'actor yaw differences', 'max player error', 'max actor error'))
    failed = False
    for item in sorted(house):
        a, b = house[item], town[item]
        pairs = [(x, y) for left, right in zip(a, b) for x, y in zip(left, right)]
        diffs = [sum(x[k] != y[k] for x, y in pairs) for k in (4, 5, 12, 13, 14)]
        errors = []
        for base in (10, 6):
            error = 0
            for axis in range(2):
                delta = value(a[0][0][6+axis])-value(b[0][0][6+axis])
                error = max(error, max(abs(value(x[base+axis])-value(y[base+axis])-delta)
                                       for x, y in pairs))
            errors.append(error)
        writer.writerow((f'{item:04X}', *diffs, *(f'{e:.6f}' for e in errors)))
        failed |= any(diffs) or max(errors) > .001
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('house', type=Path)
    parser.add_argument('town', type=Path)
    parser.add_argument('--end', choices=('west', 'east'))
    parser.add_argument('--catalog', type=Path)
    parser.add_argument('--require-large', action='store_true',
                        help='Require every six- and nine-cell floor candidate at the chosen end')
    args = parser.parse_args()
    if args.require_large and not args.end:
        parser.error('--require-large requires --end')
    shapes = {}
    if args.end:
        if not args.catalog:
            parser.error('--end requires --catalog')
        data = args.catalog.read_bytes()
        shapes = {int(r[0], 16): r[4] for r in catalog.checklist(data, catalog.audit(data))
                  if r[1] in ('candidate', 'large trial')}
    house = capture(args.house, args.end, shapes)
    town = capture(args.town, args.end, shapes)
    if args.require_large:
        missing = {item for item, shape in shapes.items() if shape in (3, 4)} - house.keys()
        if missing:
            raise ValueError(f'Missing large model {min(missing):04X}')
    sys.exit(report(house, town, sys.stdout))
