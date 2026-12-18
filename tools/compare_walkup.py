"""Compare walking into furniture with a stick, then tapping A."""
import argparse
import csv
from pathlib import Path
import sys

from compare_distance import outcome
from compare_display import blocks
from compare_reach import ANGLES, SIDES, position

OFFSETS = (0, 6, 14, -14, 14.01, -14.01, 15, -15, 16, -16, 18, -18)
STICK = (0x40000000, 0x80000000, 0x10000000, 0x20000000)


def capture(path):
    batches = list(blocks(path.read_bytes()))
    if len(batches) != 1 or len(batches[0]) != 10940:
        raise ValueError('Expected a complete 48-approach trial')
    rows = batches[0]
    item = rows[0][0]
    if rows[0][2] != item or rows[-1][2] != item or rows[-1][9]:
        raise ValueError('Failed pocket transfer')
    return rows


def window(rows, side, index):
    start = 260 + 220*(side*len(OFFSETS)+index)
    group = rows[start:start+220]
    offset = OFFSETS[index]
    x, z = position(group[12])
    expected = ((offset, 46), (offset, -46), (-46, offset), (46, offset))[side]
    if max(abs(x-expected[0]), abs(z-expected[1])) > .001 or group[12][5] != ANGLES[side]:
        raise ValueError(f'Obstructed {SIDES[side]} starting point at {offset}')
    for i, row in enumerate(group):
        pressed = STICK[side] if 12 <= i < 42 else int(60 <= i < 65)
        if (not row[9] or row[9] != rows[260][9] or row[6:8] != rows[260][6:8]
                or row[8] or row[12] != 2 or row[2] != 0x7ffe or row[15] != pressed):
            raise ValueError(f'Unexpected actor or input at {start+i}')
    if group[12][4] != 12 or not any(row[4] == 13 for row in group[12:42]):
        raise ValueError(f'Missing walk at {start}')
    return group[12:]


def report(house, town, east_house, east_town, output):
    item, = {rows[0][0] for rows in (house, town, east_house, east_town)}
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('item', 'side', 'offset', 'house', 'town', 'clip differences',
                     'yaw differences', 'state differences', 'max position error'))
    failed = False
    for side in range(4):
        # The eastern route at X 272 crosses existing room furniture.
        # Compare both scenes from a second complete run at X 240.
        pair = (east_house, east_town) if side == 3 else (house, town)
        for index, offset in enumerate(OFFSETS):
            a, b = (window(rows, side, index) for rows in pair)
            diffs = [sum(r[j] != s[j] for r, s in zip(a, b)) for j in (4, 5, 13)]
            error = max(abs(x-y) for r, s in zip(a, b) for x, y in zip(position(r), position(s)))
            writer.writerow((f'{item:04X}', SIDES[side], offset, outcome(a[48:]), outcome(b[48:]),
                             *diffs, f'{error:.6f}'))
            failed |= any(diffs) or error > .001
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('house', 'town', 'east_house', 'east_town'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    sys.exit(report(*(capture(p) for p in vars(args).values()), sys.stdout))
