"""Check standard single-point switching across dark gaps on private EUR WA saves."""
import argparse
from pathlib import Path

import numpy as np

from check_independent_switches import point, read, shade, snow


def check(root, ffmpeg):
    for i, lab in enumerate('UVYZ'):
        room = read(root, 6136 if i < 2 else 6138, 'ABCD'[i], i)
        baseline = read(root, 6136, lab, i)
        final = read(root, 6142, lab, i)
        dim, bright = [np.array(point(baseline[t], 38)) for t in (200, 280)]
        for t in range(190, 1110):
            a, b = baseline[t], final[t]
            if not shade(room[t]) == shade(a) == shade(b):
                raise ValueError(f'{lab} shade at {t}')
            if i < 2:
                if a[32:45] != b[32:45]:
                    raise ValueError(f'{lab} nearby regression at {t}')
                continue
            gain = round(point(room[t-1], 56)[1], 6)
            if i == 3 and b[24]:
                near = gain > 0
                rgb = bright*gain if near else dim*(.5 if point(room[t], 56)[1] > .01 else 1)
            else:
                index = round(gain*5)
                near = index >= 2
                rgb = (dim, dim*.5, bright*.25, bright*.5, bright*.75, bright)[index]
            if (not b[8] or not b[32] or point(b, 36)[0] != 100
                    or point(b, 33) != (1360, 136, 944 if near else 816)
                    or not np.allclose(point(b, 38), rgb, atol=1e-6)
                    or not np.allclose(point(b, 42), rgb*.25, atol=1e-6)):
                raise ValueError(f'{lab} endpoint at {t}')
        if i < 2:
            continue
        runs = (6136, 6140, 6141, 6142)
        patches = [np.array(list(snow(root, ffmpeg, run, lab))) for run in runs]
        jumps = [p[:, 0].max() for p in patches]
        result = patches[-1]
        print(lab, 'jumps', np.round(jumps, 2), 'final maxima', result.max(0).round(2))
        if (jumps[-1] >= jumps[0]*.4 or result[:, 1:3].max() > 2
                or result[:, 3].min() < 74 or (i == 3 and result[:, 4].max() > 1)):
            raise ValueError(f'{lab} unexpected ground response')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    check(args.root, args.ffmpeg)
