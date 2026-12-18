"""Compare player facing, motion clips and both hand joints across isolated Azahar trials."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read

OFFSETS = (0, 6, -6, 12, -12, 14, -14, 0)


def trials(directory, run):
    rows = read(directory/f'Pa{run}.bin', 900*len(OFFSETS))
    return np.array(rows, dtype='<u4').reshape(len(OFFSETS), 900, 16)


def joints(rows):
    player = rows[:, 5:8].copy().view('<f4')
    hands = rows[:, 10:].copy().view('<f4').reshape(-1, 2, 3)
    # The village bends the rendered model around the X axis. Lateral
    # reach and hand separation survive this rotation and translation.
    return np.column_stack((hands[:, :, 0]-player[:, :1],
                            np.linalg.norm(hands[:, 0]-hands[:, 1], axis=1)))


def compare(room, town, item, offset, pickup, wall, aligned):
    for log, x in ((room, 240), (town, 1296)):
        if (np.any(log[:, 0] != item) or not log[540, 9] or log[736, 2] != item
                or log[736, 9] or log[680, 4] != pickup
                or log[675, 5].view('<f4') != x+offset):
            raise ValueError(f'{item:04X} {offset} invalid placement or pickup')
    windows = [(675, 726, pickup)]
    if wall:
        windows.append((560, 620, 168))
    peak = blend = 0.
    for start, end, clip in windows:
        a, b = room[start:end], town[start:end]
        if not np.array_equal(a[:, 2:5], b[:, 2:5]):
            raise ValueError(f'{item:04X} {offset} clip, yaw or pocket at {start}')
        delta = b[:, 5:8].copy().view('<f4')-a[:, 5:8].copy().view('<f4')
        if not np.allclose(delta, [1056, 112, 768 if wall else 608], rtol=0, atol=.002):
            raise ValueError(f'{item:04X} {offset} position at {start}')
        active = a[:, 4] == clip
        if active.sum() < 20:
            raise ValueError('Missing clip')
        left, right = joints(a[active]), joints(b[active])
        blend = max(blend, float(np.max(abs(left[:4]-right[:4]))))
        if not aligned:
            left, right = left[4:], right[4:]
        if not np.allclose(left, right, rtol=0, atol=.003) or np.min(left[:, 2]) < 1:
            raise ValueError(f'{item:04X} {offset} joint mismatch during {clip}')
        peak = max(peak, float(np.max(abs(left-right))))
    return peak, blend


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=12, help='A B C D U V Y Z 0 1 2 3 trace directories')
    args = parser.parse_args()
    dirs = dict(zip('ABCDUVYZ0123', args.profiles))
    for wall, names, out, before, after, items, clips in (
        (True, 'A1CD', '0123', 1223, 1228, (0x2a0a, 0x2fcb, 0x2d6f, 0x2f81), (169, 170, 169, 170)),
        (False, 'ABCD', 'UVYZ', 1226, 1227, (0x2f28, 0x2df7, 0x2f28, 0x2df7), (37, 37, 166, 166)),
    ):
        errors, blends = [], []
        for n, m, item, clip in zip(names, out, items, clips):
            rooms, towns = trials(dirs[n], before), trials(dirs[m], after)
            repeat = trials(dirs[m], after+2)
            for a, b, c, offset in zip(rooms, towns, repeat, OFFSETS):
                if a[493, 4] != 12 or b[493, 4] != 26 or c[493, 4] != 12:
                    raise ValueError('Idle phase mismatch')
                before_peak, blend = compare(a, b, item, offset, clip, wall, False)
                aligned_peak, _ = compare(a, c, item, offset, clip, wall, True)
                errors.append(max(before_peak, aligned_peak))
                blends.append(blend)
        print(f'R{after} {len(errors)} pickups plus phase-aligned repeats, '
              f'peak joint difference {max(errors):.6f}, initial blend {max(blends):.6f}')

    for col, n in enumerate('ABCD'):
        references = trials(dirs['A1CD'[col]], 1223)
        for i, log in enumerate(trials(dirs[n], 1231)):
            angle = i % 4
            ref = references[1 if i < 4 else 6]
            yaw = (log[675:726, 3].astype(int)-angle*16384) % 65536
            xz = log[570, 5:8].copy().view('<f4')[[0, 2]]
            expected = ((1296, 1008), (1328, 976), (1296, 944), (1264, 976))[angle]
            if (not np.array_equal(ref[675:726, 3], yaw) or not np.array_equal(xz, expected)
                    or not np.array_equal(ref[560:738, 4], log[560:738, 4])
                    or log[736, 2] != ref[0, 0] or log[736, 9]):
                raise ValueError(f'R1231 {n} facing or ownership at rotation {angle}')
    print('32 rotated wall approaches and pickups')
    errors = []
    for col, (n, m) in enumerate(zip('0123', 'UVYZ')):
        rooms, towns = trials(dirs[n], 1232), trials(dirs[m], 1233)
        item = 0x2df7 if col % 2 else 0x2f28
        for a, b, offset in zip(rooms, towns, OFFSETS):
            peak, _ = compare(a, b, item, offset, 166+col//2, False, True)
            errors.append(peak)
    print(f'{len(errors)} near and far pickups, peak joint difference {max(errors):.6f}')


    for n in 'ABCD':
        rows = read(dirs[n]/'Pa1234.bin', 3200)
        idle = (233,) if n in 'AB' else (235, 236)
        for start in range(0, 3200, 320):
            trial = rows[start:start+320]
            if (trial[210][7] != 2 or trial[210][4] != 26 or
                    next((i for i in range(210, 320) if trial[i][4] == 12), None) not in idle):
                raise ValueError('Pocket menu control mismatch')
    print('40 pocket menu controls')


if __name__ == '__main__':
    main()
