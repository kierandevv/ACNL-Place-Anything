"""Compare storage taps, sustained grabs and equipped arm ownership on EUR WA."""
import argparse
from pathlib import Path

import numpy as np

from compare_pickup_pose import joints


def load(folder, run):
    rows = [np.fromfile(folder/f'{key}{run}.bin', dtype='<u4').reshape(6400, 16)
            for key in ('Pa', 'Arms', 'Frames')]
    base, arms, frames = rows
    if (np.any(base[:, 1] != np.arange(6400)) or np.any(arms[:, 1] != base[:, 1])
            or np.any(arms[:, 4] != base[:, 4]) or np.any(arms[:, 3] != base[:, 15])):
        raise ValueError(f'R{run} unsynchronized rows')
    return base, arms, frames[:, 2].copy().view('<f4')


def starts(arms):
    return [(i, cue) for i in range(1, len(arms))
            for cue in sorted(set(arms[i, 8:10]) - {0} - set(arms[i-1, 8:10]))]


def check(run, room, town, item):
    a, p, f = load(room, run)
    b, q, g = load(town, run)
    for rows in (a, b):
        if (np.any(rows[:, 0] != item) or not rows[455, 9] or rows[-1, 9]
                or tuple(rows[-1, 7:9]) != (1, 1)):
            raise ValueError(f'R{run} {item:04X} missing placement or recovery')
    error = np.abs(joints(p)-joints(q))
    peak = 0.
    for h in range(1, 20):
        start = 455+(h-1)*300
        window = slice(start, start+200)
        left, right = a[window], b[window]
        if run == 1514 and item == 0x2c3e and 7 <= h <= 14:
            # Direct standing without the initial reach. Check this
            # interruption separately and require a full repeat in R1518.
            if (right[1, 3] != 15 or right[20, 5] != 41126 or np.any(right[:, 10])
                    or np.any(right[:, 11] != 1) or np.any(right[:, 4] == 159)
                    or np.any(right[:, 9] != b[455, 9]) or np.any(right[:, 8])):
                raise ValueError(f'R1514 unexpected interruption at {h}')
            continue
        expected = h < 18
        if (np.any(left[:, [4, 5, 10, 11, 15]] != right[:, [4, 5, 10, 11, 15]])
                or np.count_nonzero(right[:, 15] == 1) != h
                or np.any(right[:, 10] == 61) != expected or np.any(right[:, 11] == 3) != expected
                or right[-1, 11] != 1 or right[-1, 10] or not right[0, 14]
                or not right[-1, 14] or not right[-1, 9]
                or starts(p[window]) != starts(q[window])):
            raise ValueError(f'R{run} {item:04X} tap {h} animation, menu or cue')
        end = start+2+np.flatnonzero(left[2:, 4] == 12)[0]
        action = slice(start+1, end-1)
        if (np.any(b[action, 14]) or not np.allclose(f[action], g[action], rtol=0, atol=.000002)):
            raise ValueError(f'R{run} {item:04X} tap {h} arm ownership or frame')
        delta = error[start+4:end].max()
        if not np.isfinite(delta):
            raise ValueError('Invalid joint')
        peak = max(peak, delta)
    if peak >= .001:
        raise ValueError(f'R{run} {item:04X} peak {peak}')
    opened = 9 if run == 1514 and item == 0x2c3e else 17
    print(f'R{run} {item:04X} {opened} opens and 2 grabs, peak hand difference {peak:.6f}')
    return peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    args = parser.parse_args()
    for run, items in ((1513, (0x29e0, 0x2c6e)), (1514, (0x2c3e, 0x29e1)),
                       (1515, (0x29eb, 0x29f6)), (1516, (0x2a38, 0x2c6e)),
                       (1518, (0x2c3e, 0x29e1))):
        start = 0 if run <= 1514 else 4
        for i, item in enumerate(items):
            check(run, args.profiles[start+i], args.profiles[start+i+2], item)


if __name__ == '__main__':
    main()
