"""Compare grip and release joints in a common, uncurved player frame."""
import csv
from pathlib import Path
import sys

import numpy as np

from compare_eject import read
from compare_two_cell_slides import SPAN, check, travel


def relative(joints, frame):
    """Invert the village's rigid camera transform without fitting to the pose."""
    basis = frame[:, :, :3]
    if (not np.isfinite(joints).all() or not np.isfinite(frame).all() or
            not np.allclose(basis.transpose(0, 2, 1) @ basis, np.eye(3), atol=.0002, rtol=0) or
            np.any(np.linalg.det(basis) <= 0)):
        raise ValueError('Invalid joint or village transform')
    return (joints - frame[:, None, :, 3]) @ np.linalg.inv(basis.transpose(0, 2, 1))


def capture(root, lab, run, outside, *, span=SPAN, trials=5):
    folder = root/f'azdense{lab}/user/sdmc/Vapecord'
    rows = read(folder/f'Pa{run}.bin', span*trials)
    raw = np.fromfile(folder/f'Reach{run}.bin', '<u4').reshape(trials*span, 48)
    if not np.array_equal(raw[:, 16:18], raw[:, :2]) or not np.all(raw[:, 18] == 31):
        raise ValueError('Missing bone or inconsistent sample')
    data = raw.view('<f4').astype(float)
    joints = data[:, 19:34].reshape(-1, 5, 3)
    if outside:
        pose = relative(joints, data[:, 34:46].reshape(-1, 3, 4))
    else:
        pose = joints - data[:, None, 2:5]
    return rows, [tuple(map(int, r[:16])) for r in raw], pose


def compare(root):
    with (Path(__file__).resolve().parents[1]/'docs/tabletop-audit.csv').open(newline='') as src:
        items = [int(row['item'], 16) for row in csv.DictReader(src) if row['shape'] == '1']
    if len(items) != 20 or len(set(items)) != 20:
        raise ValueError('Unexpected two-cell catalogue')
    for run in (2077, 2081, 2082):
        independent = run == 2082
        peaks = np.zeros(6)
        slow = releases = 0
        for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
            room = capture(root, inside, 2077, False)
            town = capture(root, outside, run, True)
            centre = (1280 if outside == 'D' else 1312, 112, 960)
            for k in range(5):
                item = items[4*k+col]
                w = slice(k*SPAN, (k+1)*SPAN)
                a, ref, hands = (v[w] for v in room)
                b, path, actual = (v[w] for v in town)
                try:
                    check(a, ref, item, (256, 0, 352), True, outside=False, independent=False,
                          house_modifier=False)
                    check(b, path, item, centre, True, outside=True, independent=independent)
                    travel(ref, path, centre, True, independent)
                    delta = abs(actual - hands)
                    if not np.isfinite(delta).all():
                        raise ValueError('Invalid joint position')
                    for start in (540, 700, 860):
                        # Independent slides leave the player in place. Compare
                        # only until the house player starts stepping.
                        stop = 35 if independent else 82
                        pose = delta[start:start+96]
                        if independent:
                            hold = actual[start+35:start+82]
                            target = np.array([[-4, 20, -13.5], [4, 20, -13.5]])
                            if (np.max(abs(hold[:, 4])) > .001 or
                                    np.any(abs(hold[:, :2]-target) > [.02, .21, .61])):
                                raise ValueError('Player stepped or lost the stationary grip')
                        first = pose[:4, :2].max()
                        settled = pose[4:stop, :2]
                        slow += int(pose[4:6, :2].max() > .1)
                        release = pose[82:, :2].max()
                        releases += int(release > 4)
                        peaks = np.maximum(peaks, [first, settled.max(), settled[:, :, 1].max(),
                                                   pose[4:stop, 2:4].max(), release,
                                                   pose[92:, :2].max()])
                except ValueError as exc:
                    raise ValueError(f'R{run} {outside} {item:04X}: {exc}') from exc
        if run == 2077:
            if (slow, releases) != (36, 60) or not 4.17 < peaks[4] < 4.18:
                raise ValueError('Missing original reach and release differences')
        else:
            limits = [1.55, .065 if independent else .002, .065 if independent else .001,
                      .08, .001, .001]
            if slow or releases or np.any(peaks > limits):
                raise ValueError(f'R{run} unexpected joint differences {peaks}')
        print(run, 'slow', slow, 'fast releases', releases, 'peaks', peaks)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
