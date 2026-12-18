"""Compare bed rolls, obstructed exits and return to pockets in EUR WA."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_floor_sweep import onsets
from compare_rest import changes, xyz


def player_cues(rows):
    return [(t, rows[t][6]) for t in range(260, len(rows))
            if rows[t][6] and rows[t][6] != rows[t-1][6]]


def middle(wide, blocked):
    if not wide:
        return [188, 192, 187, 194] if blocked else [195]
    hit = [188, 192, 187] if blocked else []
    return [188, 190, 187, *hit, 189, 191, 187, 194]


def verify(room, town, run):
    item = room[0][0]
    blocked = run != 1337
    wide = run == 1343 or (run == 1337 and item != 0x2c81)
    pickup = 780 if blocked else 660
    for rows in (room, town):
        actor = rows[260][9]
        if (not actor or rows[0][2] != item or rows[pickup][3] != 2048 or rows[-1][9]
                or any(r[0] != item or r[2] != (0x7ffe if 138 <= t <= pickup else item)
                       for t, r in enumerate(rows))
                or any(r[9] != actor or r[5] != 2 for r in rows[260:pickup+1])):
            raise ValueError(f'{item:04X} Display or pickup')
        if blocked and (not rows[0][10] or any(r[10] != rows[0][10] for r in rows)):
            raise ValueError(f'{item:04X} missing TV obstacle')
        if changes(rows[260:], 4) != [12, 13, 12, 185, 187, *middle(wide, blocked), 12, 37, 12]:
            raise ValueError(f'{item:04X} clip sequence')
    error = abs(xyz(room)+np.array([1056, 112, 608])-xyz(town)).max()
    if (not error <= .001 or any(a[4] != b[4] or a[14] != b[14] or a[3] != b[3]
                                for a, b in zip(room[260:], town[260:]))
            or any(a[15] != b[15] for a, b in zip(room[260:pickup], town[260:pickup]))):
        raise ValueError(f'{item:04X} movement')
    roll, hit = 0x1000955, 0x1000956
    if blocked:
        expected = [(387, roll), (492, hit), (582, roll)] if wide else [(402, hit)]
    else:
        expected = [(387, roll), (477, roll)] if wide else []
    expected.append((pickup+21, 0x1000557))
    if (player_cues(room) != expected or player_cues(town) != expected
            or onsets(room, 260, pickup+8) != onsets(town, 260, pickup+8)):
        raise ValueError(f'{item:04X} cue starts')
    return item, error

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs=4, type=Path, help='U V Y Z trace directories')
    args = parser.parse_args()
    coverage = {}
    for run, length, count in ((1337, 760, 13), (1342, 880, 20), (1343, 880, 13)):
        logs = [read(folder/f'Pa{run}.bin', length*count) for folder in args.folders]
        errors = []
        coverage[run] = set()
        for i in range(count):
            for k in range(2):
                room, town = [logs[j][length*i:length*(i+1)] for j in (k, k+2)]
                item, error = verify(room, town, run)
                errors.append(error)
                coverage[run].add(item)
        print(f'R{run} {len(errors)} pairs, maximum axis error {max(errors):.6f}')
    if (len(coverage[1342]) != 40 or len(coverage[1343]) != 25
            or coverage[1343] | {0x2c81} != coverage[1337] or coverage[1342] & coverage[1343]):
        raise ValueError('Unexpected bed set')


if __name__ == '__main__':
    main()
