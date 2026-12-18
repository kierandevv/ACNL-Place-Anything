"""Compare loaded-table rotation and the next three Y pickups in EUR WA."""
import argparse
import csv
from pathlib import Path
import sys

from compare_display import ROW
from compare_drag import value
from compare_table_pickup import check


def read(path, count=1400):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != count or any(r[1] != i for i, r in enumerate(rows)):
        raise ValueError(f'Incomplete trial in {path}')
    return rows


def restored(rows, left):
    # Compare the uninterrupted indoor sequence with the same sequence
    # after leaving and returning to the loaded part of town.
    if (not rows[970][9] or not rows[970][13] or
            any(r[9] or r[13] for r in rows[1080:1380]) or
            any(not r[9] or not r[13] for r in rows[1680:1780])):
        raise ValueError('Both items must stream out and back')
    if rows[1779][14] != (0xc000 if left else 0x4000) or rows[1779][6:8] != rows[970][6:8]:
        raise ValueError('TV heading or position changed during restoration')
    return rows[:980] + rows[1780:]


def rotation(a, b, left):
    yaw = 0xc000 if left else 0x4000
    stick = 0x20000000 if left else 0x10000000
    offsets = [value(a[792][j])-value(b[792][j]) for j in (6, 7)]
    peak = 0
    for t in range(792, 980):
        x, y = a[t], b[t]
        held = int(t < 866) | (stick if 817 <= t < 826 else 0)
        if (x[15] != held or x[14] != (yaw if t >= 833 else 0)
                or not x[9] or not x[13] or not y[9] or not y[13]
                or any(x[k] != y[k] for k in (3, 4, 5, 8, 10, 11, 12, 14, 15))):
            raise ValueError(f'Incorrect TV rotation at {t}')
        for j, delta in enumerate(offsets, 6):
            peak = max(peak, abs(value(x[j])-value(y[j])-delta))
    if peak > .001:
        raise ValueError(f'Centre error {peak}')
    return peak


def pickups(a, b, left):
    for t in range(792, 980):
        for j in (6, 7):
            offset = value(a[792][j])-value(b[792][j])
            if abs(value(a[t][j])-value(b[t][j])-offset) > .001:
                raise ValueError(f'Actor position differs at {t}')
    children = [(0x2ba3, 13), (0x2f28, 9)]
    if left:
        children.reverse()
    for i, (item, slot) in enumerate(children + [(0x29f0, 9)]):
        start = 992 + i*130
        clip = 37 if i == 2 else 167 if left else 166
        for rows in a, b:
            check(rows, start, item, clip, slot, True)
        if any(a[t][5] != b[t][5] for t in range(start, start+100)):
            raise ValueError(f'Player facing differs for {item:04X}')
    return [f'{item:04X}' for item, _ in children]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for side in ('left', 'right'):
        parser.add_argument('--'+side, type=Path, nargs=4, required=True,
                            metavar=('HOUSE_TURN', 'TOWN_TURN', 'HOUSE_Y', 'TOWN_Y'))
    parser.add_argument('--stream', type=Path, nargs=2, required=True, metavar=('LEFT', 'RIGHT'))
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('stick', 'peak TV centre error', 'first pickup', 'second pickup', 'table'))
    for side, path in zip(('left', 'right'), args.stream):
        a, b, c, d = map(read, getattr(args, side))
        peak = rotation(a, b, side == 'left')
        items = pickups(c, d, side == 'left')
        if pickups(c, restored(read(path, 2200), side == 'left'), side == 'left') != items:
            raise ValueError('Restored pickup order differs')
        writer.writerow((side, f'{peak:.6f}', *items, '29F0'))
