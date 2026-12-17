"""Compare paired EUR WA Display traces. Input files stay in disposable profiles."""
import argparse
import csv
from pathlib import Path
import struct
import sys

from compare import cases

ROW = struct.Struct('<16I')
FIELDS = ('item', 'approach', 'house clips', 'town clips', 'house menus', 'town menus',
          'house cue changes', 'town cue changes', 'house pickup', 'town pickup')


def blocks(data):
    if not data or len(data) % ROW.size:
        raise ValueError('Missing or partial Display sample')
    batch = []
    for row in ROW.iter_unpack(data):
        if not row[1] and batch:
            yield batch
            batch = []
        if row[1] != len(batch) or (batch and batch[0][0] != row[0]):
            raise ValueError('Missing update or changed item ID')
        batch.append(row)
    yield batch


def edges(rows, column, *, hex_id=False, skip_initial=False):
    result = []
    for i, row in enumerate(rows):
        if not i and skip_initial:
            continue
        value = row[column]
        if i and value == rows[i-1][column]:
            continue
        if hex_id and value in (0, 0xffffffff):
            continue
        label = f'{value:X}' if hex_id else str(value)
        result.append(f'{label}@{i+1}')
    return ' '.join(result)


def trial(rows):
    length = len(rows)
    if length not in (440, 460, 1060):
        raise ValueError(f'Unexpected Display trial length {length}')
    item = rows[0][0]
    if rows[0][2] != item or rows[0][9] or rows[272][2] != 0x7ffe:
        raise ValueError(f'{item:04X} did not start in pockets and leave the pocket')
    actor = rows[272][9]
    if not actor or rows[272][12] != 2:
        raise ValueError(f'{item:04X} missing ready actor')
    pickup = 'not sampled'
    if length != 440:
        if rows[-1][2] != item or rows[-1][9]:
            raise ValueError(f'{item:04X} did not return to pockets')
        pickup = 'returned'
    approaches = ('front', 'rear', 'left', 'right') if length == 1060 else ('front',)
    for i, side in enumerate(approaches):
        start = 272 + 170*i
        window = rows[start:start+(155 if length == 1060 else 68)]
        if any(r[9] != actor for r in window) or tuple(window[0][3:5]) != (6, 12):
            raise ValueError(f'{item:04X} changed actor or busy start')
        if [r[15] for r in window[:6]] != [1]*5+[0]:
            raise ValueError(f'{item:04X} requires five A polls')
        yield (f'{item:04X}', side), (edges(window, 4), edges(window, 8, hex_id=True),
                                      edges(window, 14, hex_id=True, skip_initial=True), pickup)


def read(paths):
    records = {}
    for path in paths:
        for rows in blocks(path.read_bytes()):
            for key, result in trial(rows):
                if key in records:
                    raise ValueError(f'Duplicate trial {key}')
                records[key] = result
    return records


def report(house, town, output):
    expected = {(row['item'], side) for row in cases()
                for side in (('front', 'rear', 'left', 'right')
                             if row['family'] == 'regular dresser' else ('front',))}
    if house.keys() != expected or town.keys() != expected:
        raise ValueError('Expected all 97 groups and three extra angles for each dresser')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(FIELDS)
    differences = 0
    for key in sorted(expected):
        differences += house[key][0] != town[key][0]
        writer.writerow([*key, *(v for pair in zip(house[key], town[key]) for v in pair)])
    return differences


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--house', type=Path, nargs='+', required=True)
    parser.add_argument('--town', type=Path, nargs='+', required=True)
    args = parser.parse_args()
    if report(read(args.house), read(args.town), sys.stdout):
        raise SystemExit('Player clip differences found')
