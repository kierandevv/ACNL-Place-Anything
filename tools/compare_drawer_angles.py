"""Compare off-centre storage access in paired EUR WA traces."""
import argparse
from pathlib import Path

import numpy as np

from compare_drawer_poses import starts
from compare_eject import read


def profile(folder, run, item):
    rows, arms = [np.array(read(folder/f'{kind}{run}.bin', 9280), dtype='<u4')
                  for kind in ('Pa', 'Arms')]
    if (np.any(rows[:, 0] != item) or not rows[445, 9] or rows[-1, 9]
            or tuple(rows[-1, 7:9]) != (1, 1) or np.any(arms[:, 4] != rows[:, 4])):
        raise ValueError(f'R{run} {item:04X} setup or pickup')
    return rows, arms


def approach(room, town, i, fine):
    a, p = room
    b, q = town
    t = 445+180*i
    side = 0 if fine else i % 4
    offset = (i%24+1)/32*(1 if i < 24 else -1) if fine else (0, 10, -14)[i//4%3]
    expected = [(240+offset, 367), (209, 336+offset),
                (240+offset, 305), (271, 336+offset)][side]
    length = 2 if fine else (1, 5, 9, 17)[i//12]
    win = slice(t, t+150)
    if not np.allclose(p[t, [5, 7]].copy().view('<f4'), expected, rtol=0, atol=.001):
        raise ValueError('wrong approach')
    if (a[t, 5] != (32768, 16384, 0, 49152)[side]
            or np.count_nonzero(a[win, 15] == 1) != length or a[t+2, 4] != 159
            or np.any(a[win, 10] == 61) != (side == 0)
            or np.any(a[win, 11] == 3) != (side == 0)
            or a[t+149, 4] != 12 or a[t+149, 11] != 1
            or np.any(a[win, [4, 5, 10, 11, 15]] != b[win, [4, 5, 10, 11, 15]])
            or starts(p[win]) != starts(q[win])):
        raise ValueError('clip, yaw, menu, state, cue or input')
    pos = p[win, 5:8].copy().view('<f4')
    other = q[win, 5:8].copy().view('<f4')
    error = np.abs(other-pos-[1056, 112, 704]).max()
    if not error < .001:
        raise ValueError(f'position error {error}')
    return error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    args = parser.parse_args()
    for run in range(1534, 1538):
        base = 4*(run%2)
        items = (0x2c3e, 0x29e1) if base else (0x29e0, 0x2c6e)
        for index, item in enumerate(items):
            logs = [profile(args.profiles[base+index+side], run, item) for side in (0, 2)]
            # Preserve the original NPC-interrupted trials as controls.
            # The full approach is repeated in a separate boot.
            interruptions = {1534: (26, 27, 31, 42, 43, 44), 1536: tuple(range(18, 25))}
            excluded = interruptions.get(run, ()) if item == 0x2c6e else ()
            if run in interruptions:
                repeat = 1538 if run == 1534 else 1540
                folders = args.profiles[:4] if run == 1534 else args.profiles[4:]
                retry = [profile(folders[k], repeat, item) for k in (index, index+2)]
            peak = 0.
            for i in range(48):
                try:
                    if run in interruptions:
                        peak = max(peak, approach(*retry, i, run >= 1536))
                    if i in excluded:
                        t = 445+180*i
                        rows, pose = logs[1]
                        if i in (31, 42):
                            diff = pose[t, [5, 7]].copy().view('<f4')-logs[0][1][t, [5, 7]].copy().view('<f4')
                            if np.allclose(diff, [1056, 704], rtol=0, atol=1):
                                raise ValueError('missing displacement')
                        elif rows[t+1, 3] not in (15, 58):
                            raise ValueError('missing standing interruption')
                    else:
                        peak = max(peak, approach(*logs, i, run >= 1536))
                except ValueError as error:
                    raise ValueError(f'R{run} {item:04X} trial {i} {error}') from error
            print(f'R{run} {item:04X} 48 approaches, peak position error {peak:.6f}')


if __name__ == '__main__':
    main()
