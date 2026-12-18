"""Check paired floor, near and far pickup windows on loaded tables."""
import argparse
import csv
from pathlib import Path
import sys

from compare_display import ROW
from compare_drag import value


# Input tick, item returned, player clip, actor column, scale available.
PAIR = ((792, 0x2f28, 166, 9, True), (922, 0x2ba3, 167, 13, True),
        (1052, 0x29f0, 37, 9, True))
EDGE = ((532, 0x2ba3, 167, 9, True),)


def cases(layout):
    if layout in ('direct', 'diagonal'):
        return PAIR
    if layout in ('east', 'west'):
        return EDGE
    return ((532, 0x2d31, 166 if layout == 'near' else 167, 9, True),
            (662, 0x29f0, 37, 13, False))


def check(rows, start, item, clip, column, scale):
    actor = rows[start][column]
    contact = 1 if clip == 37 else 4
    end = 28 if clip == 37 else 32
    if not actor or len(rows) < start+100:
        raise ValueError(f'Missing actor or window at {start}')
    for t, row in enumerate(rows[start:start+100]):
        phase = 2 if t < contact else 6 if t < contact+7 else 0
        if (row[8] or row[3] == 42 or row[15] != (2048 if t < 4 else 0)
                or row[4] != (clip if 2 <= t < end else 12)
                or row[2] != (0x7ffe if t < contact else item)
                or row[column] != (actor if phase else 0)
                or (column == 9 and row[12] != phase)):
            raise ValueError(f'Wrong input, clip, item or actor for {item:04X} at {start+t}')
        if scale and phase:
            expected = min(1, (contact+6-t)/7)
            if abs(value(row[14])-expected) > .00001:
                raise ValueError(f'Wrong shrink scale for {item:04X} at {start+t}')


def capture(path, layout):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != (1200 if cases(layout) == PAIR else 800) or any(
            r[1] != i for i, r in enumerate(rows)):
        raise ValueError('Incomplete table trial')
    first = rows[cases(layout)[0][0]]
    positions = {'direct': (0, 31), 'diagonal': (-32, 31), 'near': (-16, 31),
                 'far': (-16, 63), 'east': (79, -16), 'west': (-79, -16)}
    if (not first[13] or tuple(value(first[k+4])-value(first[k]) for k in (6, 7))
            != positions[layout]):
        raise ValueError(f'Unexpected setup for {layout}')
    for case in cases(layout):
        check(rows, *case)
    return rows


def compare(layout, house, town, writer):
    a, b = capture(house, layout), capture(town, layout)
    for start, item, clip, _, scale in cases(layout):
        for t in range(start, start+100):
            if a[t][5] != b[t][5]:
                raise ValueError(f'Different facing at {t}')
        writer.writerow((layout, f'{item:04X}', clip, 1 if clip == 37 else 4, 7 if scale else ''))


if __name__ == '__main__':
    layouts = ('direct', 'diagonal', 'near', 'far', 'east', 'west')
    parser = argparse.ArgumentParser(description=__doc__)
    for layout in layouts:
        parser.add_argument('--'+layout, nargs=2, type=Path, required=True, metavar=('HOUSE', 'TOWN'))
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('layout', 'item', 'player clip', 'transfer update', 'scale samples'))
    for layout in layouts:
        compare(layout, *getattr(args, layout), writer)
