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


def quarter_turn(shape, end, i):
    # Walk around the live pivot between grips, turning the starting
    # position, facing and stick together. The pivot stays in place.
    if shape not in (3, 4) or end not in ('west', 'east'):
        raise ValueError('Full turns require a large model and starting end')
    step = 1 if end == 'west' else -1
    rotation = (step*i) % 4
    dx, dz = END_CONTACT[shape]
    dx *= -step
    for _ in range(rotation):
        dx, dz = dz, -dx
    directions = (0x10000000, 0x40000000, 0x20000000, 0x80000000)
    stick = directions[(rotation + (2 if step < 0 else 0)) % 4]
    move = (stick, 164 if step > 0 else 165, 3, ((rotation+step) % 4)*16384)
    return dx, dz, ((rotation+2) % 4)*16384, move


def held_turns(rows, shape, end):
    """One grab and four stick pulses, including the blocked approaches."""
    item = rows[0][0]
    actor = rows[272][9]
    sign = 1 if end == 'west' else -1
    if shape not in (1, 3) or not actor:
        raise ValueError(f'Expected a rectangular actor for {item:04X}')
    x, z = map(value, rows[272][6:8])
    dx, dz = END_CONTACT[shape]
    if value(rows[272][10]) != x-sign*dx or value(rows[272][11]) != z+dz:
        raise ValueError(f'Unexpected held approach for {item:04X}')
    accepted = 4 if end == 'west' and shape == 3 else 2
    for t in range(272, 1219):
        r = rows[t]
        held = int(t < 1066)
        if any(start <= t < start+9 for start in (297, 537, 777, 1017)):
            held |= 0x10000000 if sign > 0 else 0x20000000
        # R470/472 diagnostic word 518 means the target covers the player.
        refusal = 518 if t >= 778 and accepted == 2 else 0
        if (r[9] != actor or r[2] != 0x7ffe or r[15] != held or r[3] == 42 or
                r[5] != 32768 or r[8] not in (0, refusal)):
            raise ValueError(f'Interrupted grab for {item:04X} at {t}')
    if rows[272][4] != 12 or rows[272][14] or rows[1218][4] != 12:
        raise ValueError(f'Invalid initial or final state for {item:04X}')
    for i in range(4):
        start = 272 + i*240
        clip = 164 if sign > 0 else 165
        phase = 3
        if i >= accepted:
            clip, phase = 159, 2
        yaw = (min(i+1, accepted)*sign % 4)*16384
        if (rows[start+27][4] != clip or rows[start+32][12] != phase or
                rows[start+214][14] != yaw):
            raise ValueError(f'Wrong held turn outcome {item:04X} turn {i}')
    if accepted == 4 and (value(rows[561][6]) != x or value(rows[562][6]) != x-32):
        raise ValueError(f'Late or missing pivot change for {item:04X}')
    return [rows[272:1219]]


def capture(path, end=None, shapes=None, circuit=False, continuous=False):
    return capture_rows(blocks(path.read_bytes()), end, shapes, circuit, continuous)


def capture_rows(batches, end, shapes, circuit=False, continuous=False):
    result = {}
    for rows in batches:
        item = rows[0][0]
        if (item in result or len(rows) != 1340 or rows[0][2] != item or
                rows[-1][2] != item or rows[-1][9]):
            raise ValueError(f'Duplicate, partial or failed pickup for {item:04X}')
        if continuous:
            if not end or circuit:
                raise ValueError('Held turns require one starting end and no circuit')
            result[item] = held_turns(rows, shapes.get(item), end)
            continue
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
        if circuit and not end:
            raise ValueError('Full turns require a starting end')
        windows = []
        for i, (stick, clip, state, yaw) in enumerate(moves):
            start = 272 + i*240
            w = rows[start:start+215]
            dx, dz, facing = offset, depth-32*(i == 1), 0x8000
            if circuit:
                dx, dz, facing, (stick, clip, state, yaw) = quarter_turn(shape, end, i)
                if (w[0][14] != ((facing+0x8000) & 0xffff) or
                        any(value(r[6]) != x or value(r[7]) != z for r in w)):
                    raise ValueError(f'Unexpected pivot or yaw at {item:04X} turn {i}')
            if (any((r[3], r[4]) != (6, 12) or r[12] != 2 for r in (w[0], w[-1])) or
                    w[0][5] != facing or any(r[3] == 42 for r in w)):
                raise ValueError(f'Busy or interrupted player at {item:04X} movement {i}')
            if ((not end and abs(offset) != 10) or value(w[0][10])-x != dx or
                    value(w[0][11])-z != dz):
                raise ValueError(f'Obstructed approach for {item:04X} movement {i}')
            for j, r in enumerate(w):
                held = int(j < 74 or (not circuit and i >= 2 and 100 <= j < 105))
                if 25 <= j < 34:
                    held |= stick
                if not actor or r[9] != actor or r[2] != 0x7ffe or r[8] or r[15] != held:
                    raise ValueError(f'Invalid input or actor at {item:04X} movement {i} +{j}')
            if (w[27][4] != clip or w[32][12] != state or w[-1][14] != yaw or
                    value(w[-1][6]) != x or value(w[-1][7]) != z-(32 if not circuit and i == 0 else 0)):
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
    route = parser.add_mutually_exclusive_group()
    route.add_argument('--continuous', action='store_true',
                       help='Hold A through four stick pulses without repositioning')
    route.add_argument('--circuit', action='store_true',
                       help='Four consecutive turns, approaching a different side each time')
    parser.add_argument('--require-large', action='store_true',
                        help='Require all six-cell candidates and, unless continuous, nine-cell candidates')
    args = parser.parse_args()
    if (args.require_large or args.circuit or args.continuous) and not args.end:
        parser.error('Select a starting --end for this test')
    shapes = {}
    if args.end:
        if not args.catalog:
            parser.error('--end requires --catalog')
        data = args.catalog.read_bytes()
        shapes = {int(r[0], 16): r[4] for r in catalog.checklist(data, catalog.audit(data))
                  if r[1] in ('candidate', 'large trial')}
    house = capture(args.house, args.end, shapes, args.circuit, args.continuous)
    town = capture(args.town, args.end, shapes, args.circuit, args.continuous)
    if args.require_large:
        required = (3,) if args.continuous else (3, 4)
        missing = {item for item, shape in shapes.items() if shape in required} - house.keys()
        if missing:
            raise ValueError(f'Missing large model {min(missing):04X}')
    sys.exit(report(house, town, sys.stdout))
