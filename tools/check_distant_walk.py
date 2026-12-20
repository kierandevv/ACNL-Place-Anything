"""Check walking reversals between four-tile lamp pairs on private Azahar saves."""
import argparse
from pathlib import Path

import numpy as np

from check_independent_switches import ITEMS, marked_frames, point, shade, trace

CROSSINGS = (489, 517, 736, 744, 983, 1011)


def compare(root, i, lab):
    room = trace(root, 6143, 'CD'[i], i+2, 1)
    old, dark, new = [trace(root, run, lab, i+2, 0) for run in (6143, 6144, 6145)]
    dim = 0
    changing = False
    for t in range(190, 1110):
        r, a, b, c = room[t], old[t], dark[t], new[t]
        on = int(t >= 225 and (t-225) % 240 < 120)
        cycle, j = divmod(t-465, 240)
        first, steps = 3+cycle*7, 21 if cycle == 1 else 31
        held = int(t >= 220 and (t-220) % 120 < 4)
        if cycle >= 0 and first <= j < first+2*steps:
            held = 0x40000000 if j < first+steps else 0x80000000
        if (not shade(r) == shade(a) == shade(b) == shade(c)
                or not r[31] == a[31] == b[31] == c[31]
                or not r[9] == a[9] == b[9] == c[9]
                or not a[5:8] == b[5:8] == c[5:8]
                or not a[32:45] == b[32:45] or not c[32] or point(c, 36)[0] != 100
                or any(abs(x+d-y) > .001 for x, d, y in zip(point(r, 5), (1088, 112, 576), point(c, 5)))
                or any(q[4] != held or q[14:17] != (1, 1, 2) or q[24:27] != (on, on, 2)
                       or q[54] != ITEMS[i] or q[46] >> 24 != 22 for q in (r, a, b, c))):
            raise ValueError(f'{lab} route at {t}')
        last = new[t-1]
        if t in CROSSINGS and a[35] == old[t-1][35]:
            raise ValueError(f'{lab} missing crossing at {t}')
        changing |= t in CROSSINGS
        if changing and dim < 5:
            pos = point(last, 33)
            expected = np.array(point(last, 38))*(5-dim)/(6-dim)
            dim += 1
        else:
            pos = point(a, 33)
            dim = 6 if changing else max(0, dim-1)
            changing = False
            expected = np.array(point(a, 38))*(6-dim)/6
        if (point(c, 33) != pos or not np.allclose(point(c, 38), expected, atol=1e-6)
                or not np.allclose(point(c, 42), expected*.25, atol=1e-6)):
            raise ValueError(f'{lab} point at {t}')


def ground(root, ffmpeg, lab, crossings=CROSSINGS, runs=(6143, 6144, 6145), minimum=70):
    wanted = sorted({t for start in crossings for t in range(start-1, start+12)})
    def sample(run):
        path = root/f'azdense{lab}/turn{run}.mkv'
        patches = {t: [frame[y:y+12, 240:252, 0].mean() for y in (55, 85, 115, 145, 175)]
                   for t, frame in marked_frames(path, ffmpeg, wanted)}
        return np.array([patches[t] for t in wanted])
    old, dark, new = [sample(r) for r in runs]
    for start in crossings:
        i = wanted.index(start-1)
        before, after = [np.abs(np.diff((p-dark)[i:i+13], axis=0)).max() for p in (old, new)]
        if before < minimum or after >= before*.4:
            raise ValueError(f'{lab} ground at {start}: {before} -> {after}')
        print(lab, start, round(before, 2), round(after, 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for index, label in enumerate('YZ'):
        compare(args.root, index, label)
        ground(args.root, args.ffmpeg, label)
