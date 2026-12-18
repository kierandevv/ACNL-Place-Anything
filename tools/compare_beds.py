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


def rotated(folders, runs, heading, expected, wide):
    """Require a clean matched pair per bed. Recheck stranded outdoor trials."""
    reference = {}
    errors = []
    pending = []
    kind = 1343 if wide else 1342
    for run in runs:
        # The short repeat covers only the pair interrupted in both passes.
        count = 1 if run == 1406 else (13 if wide else 20)
        logs = [read(folder/f'Pa{run}.bin', 880*count) for folder in folders]
        interrupted = [False, False]
        for i in range(count):
            for col in (0, 1):
                room, town = [logs[j][880*i:880*(i+1)] for j in (col, col+2)]
                if any(rows[260][14] != heading for rows in (room, town)):
                    raise ValueError(f'R{run} wrong approach at {i}/{col}')
                if room[0][0] != town[0][0]:
                    raise ValueError(f'R{run} item order at {i}/{col}')
                if any(row[4] == 28 for row in room):
                    interrupted[col] = True
                try:
                    item, error = verify(room, town, kind)
                except ValueError as exc:
                    # Keep the two observed changes of approach visible.
                    if (run, i, col) in {(1382, 6, 1), (1392, 0, 1)} and str(exc).endswith(' movement'):
                        print(f'R{run} {exc}, checking separate repeat')
                        continue
                    if not interrupted[col] or not str(exc).endswith(' Display or pickup'):
                        raise
                    pending.append(town)
                    continue
                interrupted[col] = False
                reference[item] = room
                errors.append(error)
    if set(reference) != expected:
        missing = sorted(f'{item:04X}' for item in expected - reference.keys())
        raise ValueError(f'Unexpected set for {heading:04X}, missing {missing}')
    for town in pending:
        _, error = verify(reference[town[0][0]], town, kind)
        errors.append(error)
    print(f'Heading {heading:04X}, {len(reference)} beds, {len(pending)} alternate room traces, '
          f'maximum axis error {max(errors):.6f}')


def hammock(folders):
    for side, folder in enumerate(folders):
        rows = read(folder/'Pa1405.bin', 3200)
        for i in range(8):
            trial = rows[i*400:(i+1)*400]
            north = bool(side) ^ bool(i & 2)
            clips = [12, 13, 14, 13, 12, 185+side, 187, 195 if north else 194, 12]
            if changes(trial, 4) != clips or any(
                    row[0] != i or row[2] != side+1 or row[5] != int(t >= 84)+int(t >= 213)
                    for t, row in enumerate(trial)):
                raise ValueError(f'{folder} trial {i} hammock action')
            if any(tuple(trial[t][8:11]) != (0x206b, 0x206c, 2) for t in (84, 213)):
                raise ValueError(f'{folder} trial {i} public works dispatch')
            starts = sorted((t, row[k]) for t, row in enumerate(trial) for k in (6, 7)
                            if row[k] and (not t or row[k] != trial[t-1][k]))
            if starts != [(84, 0x100095a), (213, 0x100095b)]:
                raise ValueError(f'{folder} trial {i} hammock cues {starts}')
            end = xyz(trial)[-1, [0, 2]]
            if not np.allclose(end, [1328, 913 if north else 975], rtol=0, atol=.001):
                raise ValueError(f'{folder} trial {i} hammock exit {end}')
    print('R1405 16 public works hammock entries, exits and cue pairs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs=4, type=Path, help='U V Y Z trace directories')
    parser.add_argument('--turns', nargs=4, type=Path, help='A B C D traces for rotated double beds')
    parser.add_argument('--hammock', nargs=2, type=Path, help='W X native hammock traces')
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

    if args.hammock:
        hammock(args.hammock)
    if args.turns:
        singles, doubles = coverage[1342], coverage[1343]
        rotated(args.folders, [1382, 1388], 0xc000, singles, False)
        rotated(args.turns, [1389, 1395], 0xc000, doubles, True)
        rotated(args.folders, [1396, 1402, 1406], 0, singles, False)
        rotated(args.turns, [1397, 1403], 0, doubles, True)
        rotated(args.folders, [1392, 1398], 0x4000, singles, False)
        rotated(args.turns, [1393, 1399], 0x4000, doubles, True)


if __name__ == '__main__':
    main()
