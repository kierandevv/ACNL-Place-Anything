"""Compare stereo Stop, immediate reselection, pickup and streamed restoration."""
import argparse
from pathlib import Path

from compare_turn_pickup import read
from compare_stereo_end import transition

ITEMS = (0x2a95, 0x2c4a, 0x2c4b, 0x2c4c)
NONE = 0xffffffff


def end(rows):
    for i in range(901, len(rows)):
        if rows[i][10]:
            return i
    raise ValueError('No completion signal')


def compare(house, town, start, finish):
    a, b = end(house), end(town)
    for dt in range(start, finish):
        h, o = house[a+dt], town[b+dt]
        for k in (0, 2, 3, 4, 6, 8, 9, 10, 11, 12, 15):
            if h[k] != o[k]:
                raise ValueError(f'Offset {dt}, field {k}, house {h[k]} town {o[k]}')
        if any(r[13] != NONE and r[13] >= 5 for r in (h, o)):
            raise ValueError(f'Offset {dt}, song outside test library')
        if bool(h[14]) != bool(o[14]) or (h[13] == NONE) != (o[13] == NONE):
            raise ValueError(f'Handle or selection at offset {dt}')


def transfer(rows, item, pickup):
    if rows[750][0] != item or rows[750][3] != 5 or not rows[750][11] or not rows[750][14]:
        raise ValueError('Shuffle never started')
    if rows[pickup+3][2] != 0x7ffe or rows[pickup+4][2] != item or rows[-1][2] != 0x29f0:
        raise ValueError('Stereo or support pickup')
    if any(r[6] or r[11] or r[14] or r[13] != NONE for r in rows[pickup+20:]):
        raise ValueError('Playback after pickup')


def selection(pair, col, rapid):
    delay = 60 if not rapid and col == 1 else 0
    for rows in pair:
        t = end(rows)
        if rapid and t != 946:
            raise ValueError('Wrong reselection completion offset')
        if delay:
            transition(rows, t, True)
        if rows[t+delay][8] != 160+(170 << 16) or rows[t+delay+11][3]:
            raise ValueError('Stop input or phase')
        if not delay and (rows[t+11][6], rows[t+12][6]) != (4, 0):
            raise ValueError('Cancellation must last one poll')
        if rapid or col >= 2:
            offset = (17 if col < 2 else 19) if rapid else 14
            if rows[t+offset][8] != 160+((170 if col % 2 else 46) << 16):
                raise ValueError('Second touch')
        if rapid:
            if rows[t+110][3] != 5 or rows[t+110][6] != 7 or not rows[t+110][14]:
                raise ValueError('Reselection did not play')
            if rows[t+110][11] != col % 2 or (col % 2 == 0 and rows[t+110][13]):
                raise ValueError('Wrong replay mode')
        elif any(r[3] or r[6] or r[14] for r in rows[t+delay+20:4800]):
            raise ValueError('Unexpected restart')
    compare(*pair, -1, delay+110)


def collect(pair, col):
    for rows in pair:
        t = end(rows)
        if t != (1079, 1081, 1085, 1087)[col]:
            raise ValueError('Wrong completion offset')
        if rows[t+3][13] >= 5 or rows[t+3][13] == rows[t][13]:
            raise ValueError('No change during shrink')
        if rows[1091][3] != 999 or rows[1091][13] != NONE:
            raise ValueError('Stale actor or track')
    compare(*pair, -2, 50)


def stream(rows, col):
    t = end(rows)
    song = rows[t+3][13]
    if t != 996+col or song >= 5 or song == rows[t][13] or rows[t+3][3] != 6:
        raise ValueError('Missing queued change before leaving range')
    if any(r[6] or r[14] or r[13] != NONE for r in rows[1003:1250]):
        raise ValueError('Stale playback outside range')
    if any(r[3] != 999 for r in rows[1004:1250]):
        raise ValueError('Actor still resident')
    if any(r[3] != 5 or r[13] != song or not r[11] or not r[14] for r in rows[1271:1490]):
        raise ValueError('Queued selection did not survive streaming')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--stop', type=int, default=1592)
    parser.add_argument('--rapid', type=int, default=1598)
    parser.add_argument('--pickup', type=int, nargs=2, default=(1593, 1599))
    parser.add_argument('--stream', type=int, default=1597)
    args = parser.parse_args()
    for i, item in enumerate(ITEMS):
        a, b = args.profiles[2*i:2*i+2]
        for run, size, at in ((args.stop, 5400, 5030), (args.rapid, 1800, 1480)):
            pair = [read(d/f'Pa{run}.bin', size) for d in (a, b)]
            for rows in pair:
                transfer(rows, item, at)
            selection(pair, i, size == 1800)
        pair = [read(d/f'Pa{run}.bin', 1800) for d, run in zip((a, b), args.pickup)]
        for rows in pair:
            transfer(rows, item, 1080)
        collect(pair, i)
        rows = read(b/f'Pa{args.stream}.bin', 1800)
        transfer(rows, item, 1490)
        stream(rows, i)
        print(f'{item:04X} Stop, reselection, pickup and streaming passed')


if __name__ == '__main__':
    main()
