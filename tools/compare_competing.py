"""Compare competing A targets against the indoor bell and cradle recordings."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_eject import read

ANGLES = (0, 5461, 5462, 7900, 8191, 8192, 8193, 8500, 10922, 16384)


def windows(folder, version, group, sign, town):
    start = 920 if group == 3 else 520
    rows = read(folder/f'Pa{version}.bin', start+7200)
    x, z = (1296, 944) if town else (240, 336)
    south = group == 2
    if not south:
        z += 32
    if group == 3 and (rows[619][2] != 0x2b22 or rows[619][9] or not rows[619][8]):
        raise ValueError('The first bell must be collected before replacement')
    if bool(rows[259][8]) != (group == 1) or bool(rows[259][9]) != (group != 1):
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


def compare(paths, run):
    failures = []
    for group, original in enumerate(('ABCD', 'UVYZ', 'ABCD', 'UVYZ')):
        for side, sign in enumerate((1, -1)):
            version = 1544+group
            room = windows(paths[original[2*side]], version, group, sign, False)
            profile = 'ABCDUVYZ'[2*group+side] if run else original[2*side+1]
            town = windows(paths[profile], run or version, group, sign, True)
            peak = 0
            bad = []
            for j, (a, b) in enumerate(zip(room, town, strict=True)):
                delta = max(abs(value(q[k])-value(p[k])-shift)
                            for p, q in zip(a, b) for k, shift in ((10, 1056), (11, 608)))
                peak = max(peak, delta)
                if delta > .001 or any(p[4:6] != q[4:6] or p[13:15] != q[13:15]
                                       for p, q in zip(a, b)):
                    bad.append(j)
            print(f'R{version} side {sign:+}, peak {peak:.6f}, discrepancies {bad}')
            failures.extend(bad)
    if failures:
        raise ValueError(f'{len(failures)} of 320 paired trials differ')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--run', type=int, help='Combined outdoor rerun, omit for baseline')
    args = parser.parse_args()
    compare(dict(zip('ABCDUVYZ', args.profiles)), args.run)
