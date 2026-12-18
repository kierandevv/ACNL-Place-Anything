"""Compare the first stereo reach after a blocked note with normal and repeat opens."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pickup_pose import joints
from compare_stacked_services import BASES, MIXED, INSTRUMENTS, INTERVAL, check_stack, result


def stereo_reach(profiles, run):
    history = run == 1282
    pairs = ('UY', 'VZ') if history else ('AC', 'BD')
    for pair in pairs:
        logs = [read(profiles[n]/f'Pa{run}.bin', 16*INTERVAL) for n in pair]
        for j in range(16):
            room, town = (log[j*INTERVAL:(j+1)*INTERVAL] for log in logs)
            base = BASES[2*(j % 4)+1] if history else 0x2a4b
            top = MIXED[j//4] if history else 0x2f92
            held = 5 if history else 1+j % 8
            try:
                check_stack(room, town, base, top)
                if top not in INSTRUMENTS:
                    result(room, town, base, top, True)
                elif room[600][6] or town[600][6]:
                    # R1282 records player frames, not the R1129 note clock.
                    raise ValueError('Unexpected ukulele menu')
                if top == 0x2f92 and base == 0x2a4b:
                    for rows in (room, town):
                        if any(r[15] != int(t < held) for t, r in enumerate(rows[540:550])):
                            raise ValueError('Input duration')
                        frames = [t for t in range(540, 950) if rows[t][4] == 159]
                        if frames != list(range(542, 721 if history else 542+max(2, held))):
                            raise ValueError('Held reach')
            except ValueError as exc:
                raise ValueError(f'R{run} {pair} trial {j} held {held}: {exc}') from exc
    print(f'R{run} passed 32 paired trials')


def handoff(profiles, run):
    peaks = np.zeros(3)
    sweep = run == 1437
    pairs = ('UY', 'VZ') if sweep else ('AC', 'BD')
    count = 16 if sweep else 12
    for column, pair in enumerate(pairs):
        logs = [read(profiles[n]/f'Pa{run}.bin', count*INTERVAL) for n in pair]
        for j in range(count):
            which = j % (2 if sweep else 3)
            index = (1 if column else 2) if sweep else (column+j//3) % 4
            item = (0x2bed, 0x2ca3, 0x2f92)[which]
            base = 0x2a4b if which else BASES[index]
            held = which == 1 and index != 1
            width = 1+j//2 if sweep and which else 5
            stop = 721 if held else 542+max(2, width) if which else 548
            hands = []
            for i, log in enumerate(logs):
                rows = np.array(log[j*INTERVAL:(j+1)*INTERVAL], dtype='<u4')
                if (tuple(rows[540, [0, 5, 7]]) != (base, index, item)
                        or rows[1004, 2] != item or rows[1141, 2] != base
                        or rows[600, 6] != (98 if not i and which else 0)
                        or rows[600, 3] != (15 if which else 6)):
                    raise ValueError(f'{pair} placement, pickup or menu {j}')
                if not np.array_equal(np.flatnonzero(rows[540:950, 4] == 159)+540,
                                      np.arange(542, stop)):
                    raise ValueError(f'{pair} wrong reach duration {j}')
                if run >= 1437:
                    if not np.array_equal(np.flatnonzero(rows[520:660, 8] & 1)+520,
                                          np.arange(540, 540+width)):
                        raise ValueError(f'{pair} input duration {j}')
                    if which and not np.array_equal(np.flatnonzero(rows[540:800, 3] == 15)+540,
                                                    np.arange(541+max(2, width), 720)):
                        raise ValueError(f'{pair} standing action timing {j}')
                # These traces use column 9 for player X. Y and Z are
                # irrelevant for the lateral and inter-hand distances.
                rows[:, 5] = rows[:, 9]
                hands.append(joints(rows))
            diff = np.abs(hands[0]-hands[1])
            peaks = np.maximum(peaks, [diff[a:b].max() for a, b in
                                       ((542, 544), (544, 555), (555, 755))])
    limits = [1.7, .04, .001] if run == 1281 else [.001, .045, .001]
    if run >= 1437:
        limits = [.001]*3
    if not np.all(peaks < limits):
        raise ValueError(f'Pose differences {peaks}')
    print(f'R{run} {count*2} paired hand traces, maximum differences', peaks)


def intervening(profiles, run):
    pairs = ('AC', 'BD') if run in (1444, 1517) else ('UY', 'VZ')
    matched = 0
    for column, pair in enumerate(pairs):
        logs = [read(profiles[n]/f'Pa{run}.bin', 12*INTERVAL) for n in pair]
        for j in range(12):
            case = (column+j//3) % 4
            middle = (0x2a4b, 0x2f56, 0x2a28, 0x2bed)[case]
            item = (0x2f56, middle, 0x2a4b)[j % 3]
            top = (0x2bed, 0, 0x2f92)[j % 3]
            intercepted = run == 1443 and pair == 'VZ'
            for side, log in enumerate(logs):
                rows = log[j*INTERVAL:(j+1)*INTERVAL]
                if (rows[540][0] != item or rows[540][7] != top or rows[1141][2] != item
                        or (top and rows[1004][2] != top)):
                    raise ValueError(f'{pair} wrong intervening setup {j}')
                if j % 3 == 2 or (j % 3 == 1 and not case):
                    held = j % 3 == 1 or case >= 2
                    if intercepted and j == 10 and side:
                        # No preceding note reached the outdoor handler.
                        held = False
                    if rows[600][3:5] != (15, 159 if held else 12):
                        raise ValueError(f'{pair} wrong selector pose {j}')
            if run == 1439 and pair == 'UY' and j == 5:
                # Keep the original unclassified interruption separate. It
                # entered standing directly, before the expected reach.
                trial = logs[1][j*INTERVAL:(j+1)*INTERVAL]
                if trial[540][3] != 6 or trial[541][3] != 15 or any(r[4] == 159 for r in trial[540:720]):
                    raise ValueError('Unexpected R1439 interruption trace')
                print('R1439 UY 5 interrupted before reach, excluded from paired count')
                continue
            town = logs[1][j*INTERVAL:(j+1)*INTERVAL]
            if intercepted and j == 9:
                if (town[540][11] != 2010 or town[541][10] & 2 or town[540][3] != 6
                        or town[541][3] != 15 or any(r[4] != 12 for r in town[540:758])):
                    raise ValueError('Unexpected R1443 interrupted note')
                print('R1443 VZ 9 interrupted before handler, checking ordinary follow-up')
                continue
            if run >= 1443 and not town[541][10] & 2:
                raise ValueError(f'{pair} missing press dispatch {j}')
            if intercepted and j == 10:
                reach = [i for i in range(540, 950) if town[i][4] == 159]
                if reach != list(range(542, 547)) or town[720][3] != 6:
                    raise ValueError('Unexpected held pose after intercepted note')
                continue
            if any(x[4] != y[4] for x, y in zip(*(log[j*INTERVAL+540:j*INTERVAL+950] for log in logs))):
                raise ValueError(f'{pair} different clip through service {j}')
            matched += 1
    print(f'R{run} {matched} paired trials with intervening services')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    profiles = dict(zip('ABCDUVYZ', parser.parse_args().profiles))
    stereo_reach(profiles, 1266)
    stereo_reach(profiles, 1282)
    handoff(profiles, 1281)
    handoff(profiles, 1285)
    intervening(profiles, 1284)
    handoff(profiles, 1437)
    handoff(profiles, 1438)
    intervening(profiles, 1439)
    intervening(profiles, 1443)
    intervening(profiles, 1444)
    intervening(profiles, 1517)


if __name__ == '__main__':
    main()
