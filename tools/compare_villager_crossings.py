"""Check bed exit, throw and push clearance with active villager walks."""
import argparse
from pathlib import Path

import numpy as np

from compare_turn_pickup import read


def positions(data):
    player = data[:, [11, 13]].copy().view('<f4')
    npc = data[:, [7, 10]].copy().view('<f4')
    if not np.isfinite(player).all() or not np.isfinite(npc).all():
        raise ValueError('Invalid coordinates')
    return player, npc


def walking(data, npc, start, stop):
    block = data[start:stop+1]
    if not block[0, 8] or np.any(block[:, 8] != block[0, 8]):
        raise ValueError('Missing or changed walker')
    return (block[-1, 6] > block[0, 6]
            and np.linalg.norm(npc[stop]-npc[start]) >= 1)


def crosses(npc, start, stop, center):
    path = npc[start:stop]-center
    return (path[:, 0].min() < -16 and path[:, 0].max() > 16
            and np.linalg.norm(path, axis=1).min() < 3)


def bed(data, i):
    player, npc = positions(data)
    item = (0x2c81, 0x2ae7, 0x29df, 0x29df)[i//2]
    if data[715, 0] != item or not data[715, 9] or np.any(data[715:1081, 9] != data[715, 9]):
        raise ValueError('Missing bed')
    if (data[628, 4] == 190) != (i in (5, 7)):
        raise ValueError('Wrong half')
    for start, stop, action in ((715, 716, 130), (716, 717, 134), (717, 754, 135),
                                (754, 786, 6), (786, 825, 13)):
        if np.any(data[start:stop, 15] != action):
            raise ValueError(f'Expected action {action} from {start}')
    if np.any(data[:716, 5]) or np.any(data[716:787, 5] != 1) or np.any(data[787:, 5]):
        raise ValueError('Reservation did not follow stand and walk')
    if np.linalg.norm(player[754:786]-player[754], axis=1).max() > .02:
        raise ValueError('Player drift after standing')
    target = np.array([1328, (912 if i >= 4 else 944) if i%2 else 1008])
    source = target + ([32, 0] if (i//2)%2 else [-32, 0])
    if np.any(npc[[715, 850]] != source):
        raise ValueError('Wrong bed crossing approach')
    if np.linalg.norm(player[754]-target) > 2 or np.linalg.norm(player[850]-target) < 32:
        raise ValueError('Failed to land or walk away')
    gap = np.linalg.norm(npc[715:755]-player[715:755], axis=1).min()
    if gap < 30 or np.any(np.max(np.abs(npc[715:787]-target), axis=1) < 16):
        raise ValueError('Walker entered reserved tile')
    if data[1080, 3] != 2048 or data[1081, 2] != item or data[-1, 9]:
        raise ValueError('Pickup')
    active = walking(data, npc, 715, 754)
    reopened = walking(data, npc, 850, 1030) and crosses(npc, 850, 1030, target)
    return gap if active else None, reopened


def handling(data, i, run):
    player, npc = positions(data)
    item = (0x29ef, 0x2a6a, 0x2f8d, 0x2e51)[i//2]
    if data[397, 0] != item or data[397, 2] != item:
        raise ValueError('Wrong item before Display')
    origin = np.array([1296, 976])
    start, slide = (397, 648) if run in (1659, 1661) else (398, 657)
    source = origin + ([32, 0] if i%2 else [-32, 0])
    if np.any(npc[[start, slide, 790]] != source):
        raise ValueError('Wrong crossing approach')
    if run == 1661 and i == 5:
        if (np.any(data[397:, 2] != item) or np.any(data[:, 9])
                or np.max(np.abs(npc[398]-origin)) >= 31.5):
            raise ValueError('Blocked Display must retain item')
        return False, False, False
    actor = data[398, 9]
    if (not actor or np.any(data[398:621, 9] != actor) or np.any(data[398:621, 2] != 0x7ffe)
            or np.any(data[398:444, 5]) or data[444, 5] != 1 or data[445, 5] != 2):
        raise ValueError('Display timing')
    if np.any(np.max(np.abs(npc[398:445]-origin), axis=1) < 16):
        raise ValueError('Walker in throw footprint')
    thrown = walking(data, npc, 398, 445)
    if run == 1659 and i in (1, 7):
        if data[621, 15] != 15 or np.any(data[621:, 9] != actor) or np.any(data[621:, 2] != 0x7ffe):
            raise ValueError('Unexpected dialogue outcome')
        return thrown, False, False
    if (np.any(data[657:680, 5] != 4) or data[680, 5] != 2 or
            np.any(data[657:680, 15] != 196) or np.any(data[621:1081, 9] != actor)):
        raise ValueError('Missing push')
    if (data[657, 3] != 0x40000001 or data[657, 4] != 162 or
            np.any(data[658:680, 4] != 163) or abs(player[682, 1]-975) > 2):
        raise ValueError('Push input, motion or final position')
    if run == 1663 and np.linalg.norm(player[790]-origin) < 64:
        raise ValueError('Player still occupying the old tile')
    swept = npc[657:680]-origin
    if np.any((np.abs(swept[:, 0]) < 16) & (swept[:, 1] > -48) & (swept[:, 1] < 16)):
        raise ValueError('Walker entered swept cells')
    if data[1080, 3] != 2048 or data[1081, 2] != item or data[-1, 9]:
        raise ValueError('Failed pickup at destination')
    return (thrown, walking(data, npc, 657, 680),
            walking(data, npc, 790, 1000) and crosses(npc, 790, 1000, origin))


def stool(data):
    _, npc = positions(data)
    if (data[397, 2] != 0x2a6a or np.any(data[398:621, 2] != 0x7ffe)
            or not data[398, 9] or np.any(data[398:621, 9] != data[398, 9])
            or np.any(data[398:444, 5]) or data[444, 5] != 1 or data[445, 5] != 2
            or data[620, 3] != 2048 or data[621, 2] != 0x2a6a or data[-1, 9]):
        raise ValueError('Stool throw or pickup')
    starts = np.flatnonzero(data[:, 8])
    if not len(starts):
        return False
    start = int(starts[0])
    if start < 398 or start >= 436 or not np.array_equal(npc[start], [1264, 976]):
        raise ValueError('Wrong stool approach')
    if np.any(np.max(np.abs(npc[start:445]-[1296, 976]), axis=1) < 16):
        raise ValueError('Walker in stool footprint')
    return walking(data, npc, start, 445)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=8, type=Path, help='A B C D U V Y Z')
    args = parser.parse_args()
    stands, returns, throws, pushes, lanes = (set() for _ in range(5))
    for run in (1658, 1660, 1659, 1661, 1662, 1663):
        results = []
        for i, folder in enumerate(args.profiles):
            path = folder/f'Pa{run}.bin'
            data = np.asarray(read(path, 1200), dtype='<u4')
            try:
                if run in (1658, 1660):
                    outcome = bed(data, i)
                    groups = (stands, returns)
                else:
                    outcome = handling(data, i, run)
                    groups = (throws, pushes, lanes)
            except ValueError as exc:
                raise ValueError(f'{path} {exc}') from exc
            for active, group in zip(outcome, groups):
                if active:
                    group.add(i)
            results.append(outcome)
        print(f'R{run}', [sum(map(bool, col)) for col in zip(*results)])
    repeats = sum(stool(np.asarray(read(folder/'Pa1664.bin', 760), dtype='<u4'))
                  for folder in args.profiles)
    if repeats:
        throws.add(2)
    print(f'R1664 {repeats} moving stool approaches from the west')
    if any(len(group) < 8 for group in (stands, returns, throws, pushes, lanes)):
        raise ValueError('Incomplete crossing coverage')
    print('Distinct setups for stand, return, throw, push, reopened lane',
          [len(group) for group in (stands, returns, throws, pushes, lanes)])


if __name__ == '__main__':
    main()
