"""Check EUR WA bed exits when a villager occupies the landing tile."""
import argparse
from pathlib import Path

import numpy as np

from compare_turn_pickup import read

TRIAL = 1040
ITEMS = (0x2c81, 0x2ae7, 0x29df, 0x29df)


def verify(rows, item, far, direction):
    dx, dz = direction
    actor, person = rows[520][9], rows[715][8]
    if not actor or any(r[0] != item or r[9] != actor or r[5] != 2 or r[2] != 0x7ffe
                        for r in rows[520:921]):
        raise ValueError('Missing bed')
    if not person or any(r[6] or r[8] != person for r in rows[700:785]) or not rows[805][6]:
        raise ValueError('Missing obstruction or clear retry')
    keys = {(0, -1): 0x40000000, (0, 1): 0x80000000, (1, 0): 0x10000000, (-1, 0): 0x20000000}
    side = (dx, dz) if far else (-dx, -dz)
    if rows[536][3] != keys[direction] or any(rows[t][3] != keys[side] for t in (715, 805)):
        raise ValueError('Wrong approach or exit direction')
    if (rows[628][4] == 190) != (far and item == 0x29df):
        raise ValueError('Wrong roll')
    if any(r[15] != 133 for r in rows[716:768]) or any(r[15] != 130 for r in rows[768:806]):
        raise ValueError('Missing blocked exit')
    if [rows[t][4] for t in (717, 733, 769, 808, 845)] != [
            188 if far else 189, 192 if far else 193, 187, 195 if far else 194, 12]:
        raise ValueError('Wrong clips')
    if rows[806][15] != 134 or any(r[15] != 135 for r in rows[807:844]) or rows[844][15] != 6:
        raise ValueError('Stand timing')
    if any(r[7] for r in rows[:806]+rows[922:]) or any(r[7] != 1 for r in rows[806:900]):
        raise ValueError('Landing lifetime')
    pos = np.array(rows, dtype='<u4')[:, [11, 13]].copy().view('<f4')
    start = (pos[715]//32).astype(int)
    target = start + side
    if not np.all(pos[844:900]//32 == target):
        raise ValueError('Wrong landing')
    if direction == (0, -1):
        if rows[830][10] != target[0]*256+target[1]:
            raise ValueError('Wrong reserved cell')
    elif rows[731][10] == 0x1000956 or rows[732][10] != 0x1000956:
        raise ValueError('Wrong refusal sound onset')
    if rows[920][3] != 2048 or rows[921][2] != item or rows[-1][9]:
        raise ValueError('Failed pickup')


def approach(folder, reference):
    rows = np.asarray(read(folder/'Pa1657.bin', TRIAL), dtype='<u4')
    if rows[520, 0] != 0x2ae7 or not rows[520, 8] or rows[610, 6] == 0:
        raise ValueError(f'{folder} bed approach setup')
    if not np.array_equal(rows[520:610, [3, 4, 14, 15]], reference[520:610, [3, 4, 14, 15]]):
        raise ValueError(f'{folder} changed stick, clip, facing or action')
    pos = rows[:, 11:14].copy().view('<f4')
    npc = rows[:, [7, 10]].copy().view('<f4')
    gap = np.linalg.norm(npc-pos[:, [0, 2]], axis=1)[520:610].min()
    error = np.abs(pos-reference[:, 11:14].copy().view('<f4')).max(axis=1)
    if not error[567:610].max() <= .001 or rows[921, 2] != 0x2ae7 or rows[-1, 9]:
        raise ValueError(f'{folder} failed to settle or collect')
    if gap < 31.5:
        if not error[520:550].max() > .001:
            raise ValueError(f'{folder} expected earlier contact')
        return 1
    if not error[520:610].max() <= .001:
        raise ValueError(f'{folder} changed approach without contact')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=8, type=Path, help='A B C D U V Y Z')
    args = parser.parse_args()
    for i, folder in enumerate(args.profiles):
        for run, directions in ((1656, [(0, -1)]), (1655, [(-1, 0), (0, 1), (1, 0)])):
            path = folder/f'Pa{run}.bin'
            data = read(path, TRIAL*len(directions))
            for k, direction in enumerate(directions):
                try:
                    verify(data[k*TRIAL:(k+1)*TRIAL], ITEMS[i//2], bool(i%2), direction)
                except ValueError as exc:
                    raise ValueError(f'{path} {direction} {exc}') from exc
    ref = read(args.profiles[3]/'Pa1655.bin', TRIAL*3)[:TRIAL]
    contacts = sum(approach(folder, np.asarray(ref, dtype='<u4')) for folder in args.profiles)
    if contacts != 5:
        raise ValueError('Unexpected number of contact trials')
    print('Eight westbound approaches including five early contacts')
    print('32 blocked exits, retries and pickups, 24 sound onsets')


if __name__ == '__main__':
    main()
