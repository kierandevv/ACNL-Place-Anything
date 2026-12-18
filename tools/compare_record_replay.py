"""Check stopped row selection, replays and source pickup in EUR WA."""
import argparse
from pathlib import Path

import numpy as np

from catalog import STEREO_CYCLES
from compare_eject import read


def selection(rows, item, pickup):
    if (rows[0][2] != item or any(r[0] != item or r[2] != (0x7ffe if 138 <= t <= pickup else item)
                                  for t, r in enumerate(rows))
            or rows[432][5] != 7 or rows[530][5] != 8 or rows[536][5] != 0 or rows[-1][5]):
        raise ValueError(f'{item:04X} Display, first play, Stop or pickup')


def replay(room, town, run):
    item = room[0][0]
    original = run == 1360
    pickup = 800 if original else 920
    for rows in (room, town):
        selection(rows, item, pickup)
    if original:
        if any(r[5] for r in room[536:]) or town[622][5] != 1 or town[638][5] != 7:
            raise ValueError(f'{item:04X} expected the old unwanted replay')
        return item
    second = run in (1362, 1440)
    start = 742 if second else 731
    if (room[432][4] != (3 if second else 0) or any(r[5] for r in room[536:start])
            or room[start][5] != 1 or room[start+16][4:6] != (0, 7)
            or room[927][5] != 7 or room[928][5] != 8 or room[934][5] != 0):
        raise ValueError(f'{item:04X} wrong replay timing')
    for i, (a, b) in enumerate(zip(room, town)):
        if a[4:6] != b[4:6] or a[15] != b[15]:
            raise ValueError(f'{item:04X} source or mechanical cue at {i}')
    a, b = [np.array(rows[920:935], dtype='<u4')[:, 8:14].copy().view('<f4') for rows in (room, town)]
    if not np.allclose(a, b, rtol=0, atol=.001):
        raise ValueError(f'{item:04X} position or mixer during pickup')
    return item


def quick_play(folders, run):
    logs = [read(folder/f'Pa{run}.bin', 16000) for folder in folders]
    misses = []
    for gap in range(32):
        start = (gap//2)*1000
        pair = 2*(gap%2)
        room, town = [logs[j][start:start+1000] for j in (pair, pair+1)]
        for rows in (room, town):
            selection(rows, 0x2c46, 840)
        def onset(rows):
            return next((t for t in range(570, 820) if rows[t][5]), None)
        if onset(room) != (615+gap if gap else None):
            raise ValueError(f'Unexpected native Play at gap {gap}')
        if onset(room) != onset(town):
            misses.append(gap)
        elif any(x[4:6] != y[4:6] or x[15] != y[15] for x, y in zip(room, town)):
            raise ValueError(f'Playback mismatch at gap {gap}')
    if misses != (list(range(1, 23)) if run == 1363 else []):
        raise ValueError(f'R{run} different Play timing at {misses}')
    print(f'R{run} Play mismatches {len(misses)}/32')


def quick_stop(folders, run):
    gaps = (0, 1, 2, 5, 10, 15, 20, 21, 22, 23, 24, 31)
    logs = [read(folder/f'Pa{run}.bin', 6000) for folder in folders]
    missed = []
    for j, gap in enumerate(gaps):
        start = (j//2)*1000
        pair = 2*(j%2)
        room, town = [logs[k][start:start+1000] for k in (pair, pair+1)]
        for rows in (room, town):
            if rows[432][5] != 7 or rows[599][5] != 7 or rows[841][2] != 0x2c46:
                raise ValueError('Play or pickup failed')
        def stop(rows):
            return next((t for t in range(604, 820) if rows[t][5] == 8), None)
        if stop(room) != (614+gap if gap else None):
            raise ValueError(f'Unexpected indoor Stop at gap {gap}')
        if stop(room) != stop(town):
            missed.append(gap)
        elif any(x[4:6] != y[4:6] or x[15] != y[15] for x, y in zip(room, town)):
            raise ValueError(f'Different source state at gap {gap}')
    if missed != (list(gaps[1:9]) if run == 1365 else []):
        raise ValueError(f'R{run} different Stop timing at {missed}')
    print(f'R{run} Stop mismatches {len(missed)}/12')


def shuffle_sizes(folders, run):
    sizes = (1, 2, 3, 4, 5, 6, 8, 91)
    logs = [read(path/f'Pa{run}.bin', 8000) for path in folders]
    for i, size in enumerate(sizes):
        for k in (0, 2):
            room, town = [logs[j][1000*i:1000*(i+1)] for j in (k, k+1)]
            for rows in (room, town):
                if (rows[0][2] != 0x2c46 or rows[840][2] != 0x7ffe
                        or rows[841][2] != 0x2c46 or rows[-1][5]):
                    raise ValueError(f'{size} songs, bad pickup')
                shuffled = rows[555][4]
                allowed = size >= 3
                if allowed != (shuffled < size) or rows[555][11] != allowed:
                    raise ValueError(f'{size} songs, shuffle eligibility')
                if allowed and (rows[416][4] != shuffled or rows[417][5] != 1 or rows[433][5] != 7):
                    raise ValueError(f'{size} songs, loading shuffle')
                if run == 1372:
                    if not allowed:
                        if any(r[5] or r[11] for r in rows[400:840]):
                            raise ValueError('Small library accepted Shuffle or empty Play')
                    elif k == 0:
                        if any(r[4] != shuffled or r[7] != rows[555][7] or r[5] != 7 or not r[11]
                               for r in rows[555:800]):
                            raise ValueError('Shuffle tap interrupted playback')
                    elif rows[610][5] != 8 or rows[616][5] != 0 or rows[700][11]:
                        raise ValueError('Failed Stop during shuffle')
                    continue
                target = shuffled if k == 0 and shuffled < 4 else int(shuffled == 0)
                if (rows[700][4] != target or rows[700][11] or rows[700][5] != 7
                        or (allowed and any(r[5] != 8 for r in rows[615:621]))):
                    raise ValueError(f'{size} songs, choosing row {target}')
            if any(a[5] != b[5] or a[11] != b[11] or a[15] != b[15] for a, b in zip(room, town)):
                raise ValueError(f'{size} songs, transition mismatch')
    print(f'R{run} Shuffle transitions passed for all eight library sizes')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    args = parser.parse_args()
    quick_play(args.folders[4:], 1363)
    quick_play(args.folders[:4], 1364)
    quick_stop(args.folders[4:], 1365)
    quick_stop(args.folders[:4], 1366)
    shuffle_sizes(args.folders[4:], 1369)
    shuffle_sizes(args.folders[:4], 1372)
    models = {0x2a5e, 0x2c46}.union(*STEREO_CYCLES)
    for run in (1360, 1361, 1362, 1440):
        folders = args.folders[4:] if run == 1361 else args.folders[:4]
        length = 880 if run == 1360 else 1000
        logs = [read(folder/f'Pa{run}.bin', length*13) for folder in folders]
        seen = set()
        for i in range(13):
            for k in (0, 2):
                room, town = [logs[j][length*i:length*(i+1)] for j in (k, k+1)]
                seen.add(replay(room, town, run))
        if seen != models:
            raise ValueError(f'R{run} missing music player')
        print(f'R{run} checked {len(seen)} music players')


if __name__ == '__main__':
    main()
