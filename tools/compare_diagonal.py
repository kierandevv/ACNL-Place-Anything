"""Compare indoor and outdoor heading sweeps on the EUR WA fixtures."""
import argparse
from pathlib import Path

from compare_eject import read
from compare_drag import value

ANGLES = (-12288, -10240, -8448, -8193, -8192, -8191, -7936, -6144, -4096, -2048,
          0, 2048, 4096, 6144, 7936, 8191, 8192, 8193, 8448, 12288)
EDGE = (10241, 10496, 10752, 10800, 10921, 10922, 10923, 10924, 11008, 11264,
        11520, 11776, 12032, 12287, 10880, 10912, 10944, 11040, 11136, 11392)
OFFSETS = (0, 6, -6, 14, -14)


SIDES = (-10923, -10922, -8193, 8193, 10922)


def check_trial(room, town, item, trial, angle, side=0):
    shift = OFFSETS[trial//20]
    x, z = ((shift, 31), (-31, shift), (shift, -31), (31, shift))[side]
    yaw = ((32768, 16384, 0, 49152)[side]+angle) % 65536
    if (room[12][5] != yaw or (room[14][4] == 159) != (abs(angle) <= 10922)
            or value(room[12][6]) != 240+x or value(room[12][7]) != 368+z):
        raise ValueError('Wrong starting pose or indoor reach')
    peak = 0
    for t, (a, b) in enumerate(zip(room, town)):
        if (a[0] != item or a[0] != b[0] or a[2] != 0x7ffe or b[2] != 0x7ffe
                or a[8] != trial or b[8] != trial or not a[9] or not b[9]
                or a[15] != int(12 <= t < 17) or b[15] != a[15]):
            raise ValueError(f'Bad fixture at {t}')
        if a[4:6] != b[4:6] or a[10:13] != b[10:13]:
            raise ValueError(f'Animation, angle or state at {t}')
        peak = max(peak, abs(value(b[6])-value(a[6])-1056), abs(value(b[7])-value(a[7])-608))
    if peak > .002:
        raise ValueError(f'Position difference {peak}')
    return peak


def compare(profiles, run, edge):
    peak = 0
    for col, pair in enumerate(('AC', 'BD') if edge == 1 else ('UY', 'VZ')):
        item = (0x2b22, 0x2b39)[col]
        logs = [read(profiles[n]/f'Pa{run}.bin', 17420) for n in pair]
        if any(r[-1][2] != item or r[-1][9] for r in logs):
            raise ValueError('Final pickup failed')
        for j in range(100):
            start = 260+170*j
            room, town = (log[start:start+170] for log in logs)
            angle = EDGE[j%20]*(-1 if col else 1) if edge else ANGLES[j%20]
            side = 0
            if edge == 2:
                angle = SIDES[j%5]
                side = (j//5) % 4
            try:
                peak = max(peak, check_trial(room, town, item, j, angle, side))
            except ValueError as exc:
                raise ValueError(f'{item:04X}, angle {angle}, offset {OFFSETS[j//20]}: {exc}') from exc
    print(f'R{run} matched 200 pairs, peak error {peak:.6f}')


def check_menu(room, town, base, angle, offset):
    if (room[540][6] != 32768+angle or value(room[540][7]) != 240+offset
            or room[540][11] >= 48 or town[540][11] >= 48):
        raise ValueError('Approach or attachment')
    accepted = abs(angle) <= 10922
    peak = 0
    for rows in (room, town):
        if (rows[540][0] != base or (rows[542][4] == 159) != accepted
                or rows[600][5] != int(not accepted or base != 0x29f0)
                or (base == 0x2a4b and (rows[600][3] == 15) != accepted)
                or (base in (0x29eb, 0x2c3e, 0x2a38) and (rows[600][14] == 3) != accepted)
                or rows[1004][2] != 0x2d02 or rows[1141][2] != base
                or rows[-1][9:11] != (0, 0)):
            raise ValueError('Incorrect target or pickup')
    for t in range(520, 1240):
        a, b = room[t], town[t]
        if (a[4:7] != b[4:7] or a[14:] != b[14:] or a[2] != b[2]
                or (a[15] != 1 and 540 <= t < 545)):
            raise ValueError(f'Clip, yaw, state, input or pocket at {t}')
        peak = max(peak, abs(value(b[7])-value(a[7])-1056), abs(value(b[8])-value(a[8])-608))
    if peak > .002:
        raise ValueError(f'Position difference {peak}')
    return peak


def menu(profiles, run, offset_test, wide=False, reverse=False):
    turns = ((-10922, -10922, 0, 0, 8192, 8192, 10922, 10922) if offset_test
             else (-10923, -10922, -8192, -4096, 4096, 8192, 10922, 10923))
    peak = 0
    if wide:
        turns = (-10922,)*4+(0,)*4
    first_column = ('AC', 'BD') if offset_test != reverse else ('UY', 'VZ')
    for col, pair in enumerate(first_column):
        logs = [read(profiles[n]/f'Pa{run}.bin', 19840) for n in pair]
        for j in range(16):
            item = (0x29f0, 0x29eb, 0x2a4b, 0x2c3e)[2*(j%2)+col]
            offset = (6 if j%4 < 2 else -6) if offset_test else 0
            if wide:
                if item == 0x29f0:
                    item = 0x2a38
                offset = (10 if j%8 < 4 else 14)*(1 if j%4 < 2 else -1)
            room, town = (log[j*1240:(j+1)*1240] for log in logs)
            try:
                peak = max(peak, check_menu(room, town, item, turns[j//2], offset))
            except ValueError as exc:
                raise ValueError(f'R{run} {item:04X}, trial {j}: {exc}') from exc
    print(f'R{run} matched 32 pairs, peak error {peak:.6f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    parser.add_argument('--runs', nargs=3, type=int, default=(1146, 1147, 1148))
    parser.add_argument('--menus', nargs=2, type=int, metavar=('CENTER', 'OFFSET'))
    parser.add_argument('--limits', type=int, help='10 and 14 unit offsets')
    parser.add_argument('--swap-offsets', action='store_true', help='Six-unit retest in U V Y Z')
    args = parser.parse_args()
    profiles = dict(zip('ABCDUVYZ', args.profiles))
    for edge, run in enumerate(args.runs):
        compare(profiles, run, edge)
    if args.menus:
        for offset_test, run in enumerate(args.menus):
            menu(profiles, run, bool(offset_test), reverse=bool(offset_test and args.swap_offsets))
    if args.limits:
        menu(profiles, args.limits, True, wide=True)


if __name__ == '__main__':
    main()
