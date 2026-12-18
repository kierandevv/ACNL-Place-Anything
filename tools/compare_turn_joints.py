"""Compare live hand and foot paths during continuous rectangular furniture turns."""
import argparse
from pathlib import Path

import numpy as np

from compare_drag import held_turns
from compare_pickup_pose import joints

LARGE = (0x2f48, 0x2fc9, 0x2fd9, 0x2fda, 0x303f, 0x307e)
SMALL = (0x2a5f, 0x2c44)


def capture(folder, run, count):
    return [np.fromfile(folder/f'{name}{run}.bin', dtype='<u4').reshape(count, 1340, 16)
            for name in ('Pa', 'Arms', 'Feet')]


def compare(room, town, i, item, end):
    a, b = room[0][i], town[0][i]
    active = slice(272, 1219)
    for rows in (a, b):
        if rows[0, 0] != item or rows[-1, 2] != item or rows[-1, 9]:
            raise ValueError(f'{item:04X} {end} missing item or pickup')
        held_turns(rows, 3 if item in LARGE else 1, end)
    if np.any(a[active, [4, 5, 12, 13, 14]] != b[active, [4, 5, 12, 13, 14]]):
        raise ValueError(f'{item:04X} {end} motion differs')
    errors = []
    for x, y in zip(room[1:], town[1:]):
        for pose, rows in ((x[i], a), (y[i], b)):
            if (np.any(pose[:, 0] != item) or np.any(pose[:, 1] != np.arange(1340)+1340*i)
                    or np.any(pose[:, 3] != rows[:, 15]) or np.any(pose[:, 4] != rows[:, 4])):
                raise ValueError('Pose out of sync')
        delta = np.abs(joints(x[i])-joints(y[i]))
        errors.append(float(delta[280:1066].max()))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='west room, west town, east room, east town')
    args = parser.parse_args()
    peaks = []
    for run, items in ((1475, LARGE[3:]), (1476, LARGE[:3]), (1477, SMALL)):
        for j, end in enumerate(('west', 'east')):
            room, town = [capture(folder, run, len(items)) for folder in args.profiles[j*2:j*2+2]]
            for i, item in enumerate(items):
                peaks.append(compare(room, town, i, item, end))
    print('16 rectangular approaches, peak hand and foot differences', np.max(peaks, axis=0))
    if not np.all(np.array(peaks) < [.05, .5]):
        raise ValueError('Unexpected pose difference during turns')


if __name__ == '__main__':
    main()
