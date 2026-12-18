"""Compare occupied seating, attempted pickup and exit clearance in EUR WA."""
import argparse
from pathlib import Path

import numpy as np

from compare_turn_pickup import read

TRIAL = 1040
BLOCKER = 0x2a6c


def check(rows, item, blocked, right):
    actor = rows[520][9]
    obstacle = rows[520][8]
    if not actor or bool(obstacle) != blocked:
        raise ValueError('Wrong setup')
    if any(r[0] != item or r[9] != actor or r[8] != obstacle or r[2] != 0x7ffe
           or r[5] != 2 for r in rows[520:856]):
        raise ValueError('Seat or blocker moved out of its slot')
    if any(r[15] != 124 or r[4] != 174 for r in rows[600:651]):
        raise ValueError('Missing seated interval')
    if any(r[3] != 2048 for r in rows[610:614]):
        raise ValueError('Missing Y while seated')
    direction = 0x10000000 if right else 0x20000000
    if any(r[3] != direction for r in rows[650:678]):
        raise ValueError('Missing exit probe')
    if rows[834][15] != 6 or rows[856][2] != item or rows[857][4] != 37 or rows[870][9]:
        raise ValueError('Clear exit or pickup')
    if blocked and (rows[951][2] != BLOCKER or rows[-1][8]):
        raise ValueError('Blocker pickup')
    if any(r[15] == 127 for r in rows[651:740]):
        return 'refused'
    return 'side' if rows[739][15] == 6 else 'seated'


def pair(a, b, item, blocked, right):
    results = [check(rows, item, blocked, right) for rows in (a, b)]
    if results[0] != results[1]:
        raise ValueError(f'Exit results {results}')
    for t in range(520, 930):
        h, o = a[t], b[t]
        if (any(h[j] != o[j] for j in (0, 2, 3, 4, 5, 14)) or bool(h[9]) != bool(o[9])
                or (t < 856 and h[15] != o[15])):
            raise ValueError(f'Input, clip, facing or action at {t}')
    xyz = [np.array(rows[520:930], dtype='<u4')[:, 11:14].copy().view('<f4') for rows in (a, b)]
    error = np.abs(xyz[0]+[1056, 112, 608]-xyz[1]).max()
    if not error <= .001:
        raise ValueError(f'Player position error {error}')
    return results[0], error


def villager(rows, item, entry, direction, retry):
    start, stop = (536, 584) if entry else (650, 704)
    person = rows[start][8]
    actor = rows[520][9]
    if not person or any(r[6] or r[8] != person for r in rows[start:stop]):
        raise ValueError('Missing villager at target')
    if not actor or any(r[0] != item or r[9] != actor or r[2] != 0x7ffe
                        for r in rows[520:856]):
        raise ValueError('Seat changed')
    if any(r[3] != direction for r in rows[start:start+28]):
        raise ValueError('Missing stick attempt')
    if entry:
        if any(r[15] not in (6, 13) for r in rows[536:602]) or rows[600][15] != 6:
            raise ValueError('Occupied entry')
        if any(r[3] != direction or not r[6] for r in rows[616:648]):
            raise ValueError('Missing clear approach')
    elif rows[649][15] != 124 or any(r[15] in (6, 125, 126) for r in rows[650:740]):
        raise ValueError('Occupied exit')
    elif not any(r[15] == 127 for r in rows[651:740]):
        raise ValueError('Missing refusal')
    if rows[739][15] != 124 or rows[740][3] != retry or not rows[740][6]:
        raise ValueError('Missing clear exit attempt')
    if not any(r[15] == 126 for r in rows[741:834]) or rows[834][15] != 6:
        raise ValueError('Failed to stand')
    if rows[855][3] != 2048 or rows[856][2] != item or rows[-1][9]:
        raise ValueError('Failed to collect seat')


def check_villagers(profiles):
    west, east, north, south = 0x20000000, 0x10000000, 0x40000000, 0x80000000
    for i, folder in enumerate(profiles):
        for run in (1644, 1645):
            entry = run == 1644 and i % 2 == 0
            if run == 1644:
                item = (0x29ef, 0x2a6a, 0x2f8d, 0x2e51)[i//2]
                retry = east if i >= 6 else south
                direction = (west if i >= 6 else north) if entry else retry
            else:
                item = (0x29ef, 0x2a6a)[(i//2) % 2]
                direction = east if i >= 4 else west
                retry = south if i % 2 else direction
            path = folder/f'Pa{run}.bin'
            try:
                villager(read(path, TRIAL), item, entry, direction, retry)
            except ValueError as exc:
                raise ValueError(f'{path} {exc}') from exc
    print('16 occupied approaches and exits, clear retries and pickups')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=8, type=Path, help='A B C D U V Y Z')
    args = parser.parse_args()
    sets = {
        1634: (0x29e2, 0x2f8d),
        1635: (0x29ef, 0x2a6a),
        1636: (0x2a0f, 0x2f2a, 0x29e3, 0x2c71, 0x2b42, 0x2f8d, 0x29ef, 0x2a6a),
        1637: (0x2da0, 0x2e51),
    }
    sets[1643] = sets[1636]
    worst = 0
    counts = dict(side=0, seated=0, refused=0)
    for run, items in sets.items():
        for col in range(4):
            group = items if run in (1636, 1643) else [items[col//2]]
            right = (run in (1636, 1643) and col >= 2) or (run == 1637 and col < 2)
            profiles = args.profiles[col*2:col*2+2]
            logs = [read(folder/f'Pa{run}.bin', TRIAL*len(group)) for folder in profiles]
            for k, item in enumerate(group):
                blocked = bool(col % 2)
                rows = [log[k*TRIAL:(k+1)*TRIAL] for log in logs]
                expected = 'seated'
                if item in (0x29ef, 0x2a6a, 0x2a0f, 0x2f2a, 0x2da0):
                    expected = 'refused' if blocked else 'side'
                try:
                    result, error = pair(*rows, item, blocked, right)
                    if result != expected:
                        raise ValueError(f'Expected {expected}, got {result}')
                except ValueError as exc:
                    raise ValueError(f'R{run} pair {col+1} {item:04X} {exc}') from exc
                counts[result] += 1
                worst = max(worst, error)
    check_villagers(args.profiles)
    print(f'{sum(counts.values())} pairs {counts}, maximum axis error {worst:.6f}')


if __name__ == '__main__':
    main()
