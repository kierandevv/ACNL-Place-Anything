"""Compare competing A targets against the indoor bell and cradle recordings."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_eject import read

ANGLES = (0, 5461, 5462, 7900, 8191, 8192, 8193, 8500, 10922, 16384)


def windows(folder, version, group, sign, town, cold=False, *, corner=None, setup_run=1549):
    start = 920 if cold or group == 3 else 1320 if corner else 520
    rows = read(folder/f'Pa{version}.bin', start+7200)
    x, z = (1296, 944) if town else (240, 336)
    south = group == 2
    if not south:
        z += 32
    if corner:
        x, z = corner
        if not cold and (not all(rows[539][8:10]) or any(r[8] or r[9] for r in rows[760:940])):
            raise ValueError('Missing placement or unload across block boundary')
    setup = read(folder/f'Pa{setup_run}.bin', 1200) if cold else rows
    if cold and (not all(setup[959][8:10]) or setup[960][15] != 8 or
                 setup[1068][15] != 1 or any(r[15] for r in rows[:start])):
        raise ValueError('Missing save input or unexpected input before restoration')
    if group == 3 and (setup[619][2] != 0x2b22 or setup[619][9] or not setup[619][8]):
        raise ValueError('The first bell must be collected before replacement')
    if bool(setup[259][8]) != (group == 1) or bool(setup[259][9]) != (group != 1):
        raise ValueError('Incorrect initial placement order')
    actors = rows[start][8:10]
    if not all(actors) or actors[0] == actors[1]:
        raise ValueError('Missing pair')
    for j in range(40):
        first = start + j*180 + 12
        trial = rows[first:first+168]
        yaw = sign*ANGLES[j % 10]
        yaw = yaw % 65536 if south else 32768-yaw
        r = trial[0]
        if (r[4:6] != (12, yaw) or value(r[10]) != x+sign*(j//10 % 2)
                or value(r[11]) != z+(1 if south else -1)*(j//20)
                or trial[2][4] != 159):
            raise ValueError(f'{folder} trial {j} unexpected approach or reach')
        for t, r in enumerate(trial):
            if (r[6:10] != (x+sign*32, z, *actors) or r[2] != 0x7ffe or r[12] != 2
                    or r[15] != int(t < 5) or r[3] == 42):
                raise ValueError(f'{folder} trial {j} invalid fixture at +{t}')
        yield trial


def differences(room, town, offsets=(1056, 608)):
    peak = 0
    bad = []
    for j, (a, b) in enumerate(zip(room, town, strict=True)):
        delta = max(abs(value(q[k])-value(p[k])-shift)
                    for p, q in zip(a, b) for k, shift in enumerate(offsets, 10))
        peak = max(peak, delta)
        if delta > .001 or any(p[4:6] != q[4:6] or p[13:15] != q[13:15]
                               for p, q in zip(a, b)):
            bad.append(j)
    return peak, bad


def restarted(paths, version):
    failures = 0
    for pair, group in enumerate((0, 1, 3)):
        room, town = (windows(paths[2*pair+j], version, group, 1, bool(j), True)
                      for j in range(2))
        peak, bad = differences(room, town)
        print(f'R{version} setup {group}, peak {peak:.6f}, discrepancies {bad}')
        failures += len(bad)
    if failures:
        raise ValueError(f'{failures} of 120 post-restart pairs differ')


def compare(paths, run):
    failures = []
    for group, original in enumerate(('ABCD', 'UVYZ', 'ABCD', 'UVYZ')):
        for side, sign in enumerate((1, -1)):
            version = 1544+group
            room = windows(paths[original[2*side]], version, group, sign, False)
            profile = 'ABCDUVYZ'[2*group+side] if run else original[2*side+1]
            town = windows(paths[profile], run or version, group, sign, True)
            peak, bad = differences(room, town)
            print(f'R{version} side {sign:+}, peak {peak:.6f}, discrepancies {bad}')
            failures.extend(bad)
    if failures:
        raise ValueError(f'{len(failures)} of 320 paired trials differ')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs='+', help='A B C D U V Y Z or 4 5 6 7 8 9 for --cold')
    parser.add_argument('--run', type=int, help='Combined outdoor rerun, omit for baseline')
    parser.add_argument('--cold', action='store_true', help='Compare matching cold restarts')
    args = parser.parse_args()
    if args.cold:
        if len(args.profiles) != 6 or not args.run:
            parser.error('--cold needs six profiles and --run')
        restarted(args.profiles, args.run)
    elif len(args.profiles) != 8:
        parser.error('Expected eight profiles')
    else:
        compare(dict(zip('ABCDUVYZ', args.profiles)), args.run)
