"""Check front approaches and bed audio against paired EUR WA Azahar traces."""
import argparse
import csv
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_floor_sweep import onsets, sounds


def trials(folders, run, count):
    logs = [read(path/f'Pa{run}.bin', count*600) for path in folders]
    for j in range(count):
        for k in range(2):
            room, town = [logs[i][600*j:600*j+600] for i in (k, k+2)]
            if room[0][0] != town[0][0]:
                raise ValueError('Item order changed')
            yield j*2+k, room, town


def changes(rows, field):
    return [r[field] for i, r in enumerate(rows) if not i or r[field] != rows[i-1][field]]


def check(rows, bed):
    item = rows[0][0]
    actor = rows[260][9]
    middle = [185, 187, 194] if bed else [171, 174, 175]
    if (not actor or rows[0][9] or rows[0][2] != item or rows[500][3] != 2048
            or any(r[0] != item for r in rows)
            or any(r[9] != actor or r[5] != 2 or r[2] != 0x7ffe for r in rows[260:501])
            or rows[501][5] != 6 or any(r[2] != item for r in rows[501:]) or rows[-1][9]
            or changes(rows[260:], 4) != [12, 13, 12, *middle, 12, 37, 12]):
        raise ValueError(f'{item:04X} invalid Display, approach or pickup')


def xyz(rows):
    return np.array(rows[260:], dtype='<u4')[:, 11:14].copy().view('<f4')


def cues(starts):
    return ' '.join(f'{tick}/{cue:X}' for tick, cue in starts)


def compare(room, town, bed, old):
    item = room[0][0]
    for rows in room, town:
        check(rows, bed)
    delta = abs(xyz(room)+np.array([1056, 112, 608])-xyz(town)).max()
    if (not delta <= .001 or any(a[4] != b[4] or a[14] != b[14] or a[3] != b[3]
                                  for a, b in zip(room[260:], town[260:]))
            or any(a[15] != b[15] for a, b in zip(room[260:500], town[260:500]))):
        raise ValueError(f'{item:04X} movement mismatch')
    left, right = [onsets(rows, 260, 500) for rows in (room, town)]
    expected = [(309, 0x100095a), (390, 0x100095b)] if old else left
    if right != expected or (bed and not left):
        raise ValueError(f'{item:04X} expected {expected}, got {right}')
    live = sum(sounds(a) != sounds(b) for a, b in zip(room[260:500], town[260:500]))
    return [f'{delta:.6f}', cues(left), cues(right), live]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs=8, type=Path, help='A B C D U V Y Z trace directories')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for run in (1312, 1313, 1314, 1316, 1315, 1319):
        old = run == 1315
        bed = old or run == 1319
        count = 32 if bed else 4 if run == 1316 else 28
        folders = args.folders[:4] if old else args.folders[4:]
        for i, room, town in trials(folders, run, count):
            item = f'{room[0][0]:04X}'
            if run == 1313 and i in (42, 44, 46):
                if item != {42: '2DBF', 44: '2DC5', 46: '2DD5'}[i]:
                    raise ValueError('Unexpected interrupted trial')
                continue
            rows.append([item, run, i, *compare(room, town, bed, old)])
    ids = lambda run: {r[0] for r in rows if r[1] == run}
    seats = set.union(*(ids(v) for v in (1312, 1313, 1314, 1316)))
    if (len(seats) != 168 or len(ids(1319)) != 64 or ids(1319) != ids(1315)
            or not {'2DBF', '2DC5', '2DD5'} <= ids(1316)):
        raise ValueError('Incomplete comparison')
    with args.output.open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['item', 'run', 'index', 'max axis error', 'room starts',
                         'town starts', 'live cue differences'])
        writer.writerows(rows)


if __name__ == '__main__':
    main()
