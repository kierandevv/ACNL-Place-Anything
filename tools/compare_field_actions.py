"""Verify ground removal, item ownership and restored playback in EUR WA."""
import argparse
from pathlib import Path

from compare_ground_restore import ALL, BLOCKED, EMPTY
from compare_turn_pickup import read


def state(rows, start, stop, mask):
    for t in range(start, stop):
        row = rows[t]
        if row[6] != mask or row[0] != mask.bit_count():
            raise ValueError(f'Unexpected active set at {t}')
        if mask == ALL:
            if row[9] != 9 or not row[10] or row[11] != 7 or row[12] >= 38:
                raise ValueError(f'Stereo failed to play at {t}')
        elif row[9:12] != (0, 0, 0):
            raise ValueError(f'Playback while blocked at {t}')


def transitions(rows, column, expected):
    observed = [(t, row[column]) for t, row in enumerate(rows)
                if t == 0 or rows[t-1][column] != row[column]]
    if observed != expected:
        raise ValueError(f'Unexpected changes in column {column}: {observed}')


def check(rows, trial, second):
    if any(row[13:15] != (0, 1) or (row[6] & 0x108 and not row[6] & 4) for row in rows):
        raise ValueError('Lost song selection or unsupported child')
    ground, pocket = [(0, EMPTY)], [(0, EMPTY)]
    if trial == 551:
        for i, item in enumerate((0x7e, 0x7f, 0x2001) if second else (0x7c, 0x7d, 0xcc)):
            start = 300+i*900
            fruit = item == 0x2001
            ground.extend([(start+195, item), (start+(518 if fruit else 526), EMPTY)])
            if fruit:
                pocket.append((start+518, item))
            if rows[start+510][15] != 2048 or rows[start+511][3] != (61 if fruit else 64):
                raise ValueError(f'Unexpected action for {item:04X}')
            state(rows, start+150, start+250, 0)
            state(rows, start+400, start+661, BLOCKED)
            state(rows, start+705, start+900, ALL)
    else:
        state(rows, 340, 490, ALL)
        state(rows, 650, 790, 0)
        if rows[1130][15] != (1 if trial == 548 else 2048):
            raise ValueError('Missing action button')
        if trial == 546:
            ground.extend([(730, 0x9d if second else 0x9e), (1137, EMPTY)])
            if rows[1136][3] != 93 or rows[1136][7] != int(second):
                raise ValueError('Wrong hole or pattern action')
            clear = 1450 if second else 1178
        elif trial == 547:
            if second:
                ground.extend([(730, 0xc9), (1138, EMPTY)])
                pocket.append((1321, 0x2959))
                if [rows[t][3] for t in (1131, 1168, 1302)] != [65, 66, 62]:
                    raise ValueError('Missing lucky clover sequence')
            else:
                ground.extend([(730, 0x2001), (1138, EMPTY), (1343, 0x2001), (1748, EMPTY)])
                pocket.extend([(1020, 0x2f28), (1710, EMPTY), (1748, 0x2001)])
                if rows[1158][3] != 63 or rows[1740][15] != 2048:
                    raise ValueError('Missing full-pocket refusal or retry')
            clear = 1920
        elif trial == 548:
            ground.append((730, 0x9e))
            if rows[911][8] >> 16 != (0x3351 if second else 0x3359):
                raise ValueError('Wrong equipped tool')
            if not second:
                if rows[1138][3] != 82:
                    raise ValueError('No shovel fill')
                ground.append((1140, EMPTY))
            clear = 1699 if second else 1183
        elif trial == 550:
            pocket.append((1020, 0x2f28))
            if second:
                ground.extend([(730, 0x7e), (1146, EMPTY)])
                clear = 1450
            else:
                ground.extend([(730, 0xc9), (1138, EMPTY), (1429, 0xc9), (1748, EMPTY)])
                pocket.extend([(1710, EMPTY), (1951, 0x2959)])
                if rows[1131][8] & 255 != 4 or rows[1741][8] & 255 != 3:
                    raise ValueError('Missing special refusal or successful retry')
                clear = 2250
        else:
            raise ValueError('Unknown trial')
        state(rows, 990, clear+1, BLOCKED)
        if trial in (546, 548):
            if not (trial == 548 and second):
                state(rows, clear+45, 1700, ALL)
            state(rows, 1860, 2000, 0)
            state(rows, 2250, 2400, BLOCKED if trial == 548 and second else ALL)
        else:
            state(rows, clear+45, 2400, ALL)
    transitions(rows, 5, ground)
    transitions(rows, 2, pocket)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    args = parser.parse_args()
    for trial in (546, 547, 548, 550, 551):
        for second, directory in enumerate((args.first, args.second)):
            rows = read(directory / f'Pa{trial}.bin', 3000 if trial == 551 else 2400)
            check(rows, trial, second)
        print(f'R{trial} both profiles verified')
