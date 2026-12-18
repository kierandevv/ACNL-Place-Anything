"""Check large outdoor pieces after two house visits per item in EUR WA."""
import argparse
from pathlib import Path
from struct import pack, unpack

import catalog
from compare_turn_pickup import read


def packed(*values):
    return int.from_bytes(bytes(values), 'little')


def position(r):
    return unpack('<ff', pack('<II', *r[6:8]))


def changes(rows, j):
    return [(i, row[j]) for i, row in enumerate(rows) if not i or row[j] != rows[i-1][j]]


def visit(rows, shape, k):
    item = rows[0][0]
    if any(r[0] != item for r in rows) or changes(rows, 2) != [(0, item), (138, 0x7ffe), (1939, item)]:
        raise ValueError('Pocket transfer')
    six = shape == 3
    base = packed(40, 29, 0, 12)
    pushed = packed(40, 28, 0, 12)
    turned = packed(41 if six else 40, 29, 3, 12)
    if changes(rows, 8) != [(0, 0), (138, base), (304, pushed), (884, base),
                            (1118, turned), (1698, base), (1939, 0)]:
        raise ValueError(f'Anchor or orientation {changes(rows, 8)}')
    shelf = rows[255][10]
    if not 1 <= shelf <= 180 or any(r[10:12] != (shelf, item) for r in rows[138:1939]):
        raise ValueError('Dresser reservation')
    if any(r[10] or r[11] or r[13] for r in rows[1939:]) or any(r[9] for r in rows[1946:]):
        raise ValueError('Actor or reservation left after pickup')
    if changes(rows, 5) != [(0, 2*k), (571, 2*k+1), (1391, 2*k+2)]:
        raise ValueError(f'Visit count {changes(rows, 5)}')
    for departure in (500, 1320):
        if rows[departure+13][3] != 68 or any(r[9] or r[13] for r in rows[departure+71:departure+150]):
            raise ValueError(f'Door or unload at {departure}')
    for t, clip in ((299, 162), (305, 163), (879, 160), (885, 161),
                    (1119, 165), (1699, 164), (1940, 37)):
        if rows[t][4] != clip:
            raise ValueError(f'Clip at {t}')
    normal = packed(39, 29 if six else 28, 42, 31)
    north = packed(39, 28 if six else 27, 42, 30)
    turn = packed(40, 28, 42, 31) if six else normal
    for t, bounds in ((255, normal), (485, north), (750, north), (1060, normal),
                      (1300, turn), (1600, turn), (1910, normal)):
        r = rows[t]
        if not r[9] or r[12:15] != (2, bounds, 49152 if t in (1300, 1600) else 0):
            raise ValueError(f'Actor, bounds or angle at {t}')
    for before, after in ((485, 750), (1300, 1600)):
        if position(rows[before]) != position(rows[after]):
            raise ValueError(f'Actor pivot after return at {after}')


def obstruction(house, town, shape):
    item = house[0][0]
    if town[0][0] != 0x2a6c or town[250][2] != 0x7ffe or not town[250][9]:
        raise ValueError('No outdoor blocker')
    if town[1141][2] != 0x2a6c or town[-1][2] != 0x2a6c:
        raise ValueError('Blocker pickup')
    town = town[260:]
    if shape == 3:
        pivot, depth = 256, 272
    else:
        pivot, depth = 240, 304
    for rows, dx, dz in ((house, 0, 0), (town, 1056, 976-depth)):
        if changes(rows[:860], 2) != [(0, item), (138, 0x7ffe), (759, item)]:
            raise ValueError(f'Pocket transfer {changes(rows[:860], 2)}')
        if (position(rows[255]) != (pivot+dx, depth+dz-16*(shape-2))
                or position(rows[470]) != position(rows[255])
                or position(rows[720]) != (pivot+dx, depth+dz-16*(shape-2)+32)):
            raise ValueError('Placement, blocked push or clear pull')
        if (rows[299][4], rows[308][4], rows[545][4], rows[760][4]) != (162, 159, 161, 37):
            raise ValueError('Grip, release, pull or pickup')
        if not rows[260][9] or rows[260][9] != rows[759][9] or rows[766][9]:
            raise ValueError('Actor lifetime')
    worst = 0
    for t in range(260, 850):
        a, b = house[t], town[t]
        if any(a[k] != b[k] for k in (0, 2, 4, 5, 12, 14, 15)) or bool(a[9]) != bool(b[9]):
            raise ValueError(f'Clip, angle, actor or controls at {t}')
        for j in (6, 10):
            for axis, shift in enumerate((1056, 976-depth)):
                av, bv = unpack('<ff', pack('<II', a[j+axis], b[j+axis]))
                error = abs(bv-av-shift)
                if not error <= 0.001:
                    raise ValueError(f'Position at {t}, field {j+axis}, error {error}')
                worst = max(worst, error)
    return worst



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--catalog', required=True, type=Path)
    args = parser.parse_args()
    data = args.catalog.read_bytes()
    shapes = {int(r[0], 16): r[4] for r in catalog.checklist(data, catalog.audit(data))
              if r[1] in ('candidate', 'large trial') and r[4] in (3, 4)}
    seen = set()
    for run, profiles, count in ((1604, args.profiles[:2], 1), (1605, args.profiles, 3)):
        for folder in profiles:
            rows = read(folder/f'Pa{run}.bin', 2040*count)
            for k in range(count):
                trial = rows[k*2040:(k+1)*2040]
                item = trial[0][0]
                if item not in shapes or item in seen:
                    raise ValueError(f'Unexpected model {item:04X}')
                try:
                    visit(trial, shapes[item], k)
                except ValueError as exc:
                    raise ValueError(f'{item:04X} R{run} {exc}') from exc
                seen.add(item)
    if set(shapes) != seen:
        raise ValueError(f'Missing {min(set(shapes)-seen):04X}')
    print(f'{len(seen)} models, {2*len(seen)} house visits and {4*len(seen)} movements verified')
    pairs = [(read(args.profiles[i]/'Pa1607.bin', 860),
              read(args.profiles[i+4]/'Pa1608.bin', 1260)) for i in range(2)]
    for i in range(0, 8, 2):
        house = read(args.profiles[i]/'Pa1610.bin', 7560)
        town = read(args.profiles[i+1]/'Pa1609.bin', 7560)
        for start in range(0, 7560, 1260):
            if house[start+520][8] != house[start+1119][8]:
                raise ValueError('Paused during movement')
            pairs.append((house[start+260:start+1260], town[start:start+1260]))
    checked = set()
    worst = 0
    for house, town in pairs:
        item = house[0][0]
        if item not in shapes or item in checked or item != town[260][0]:
            raise ValueError(f'Unexpected obstruction trial {item:04X}')
        try:
            worst = max(worst, obstruction(house, town, shapes[item]))
        except ValueError as exc:
            raise ValueError(f'{item:04X} {exc}') from exc
        checked.add(item)
    if checked != seen:
        raise ValueError('Incomplete wall checks')
    print(f'{len(checked)} obstruction pairs, maximum position error {worst:.6f}')


if __name__ == '__main__':
    main()
