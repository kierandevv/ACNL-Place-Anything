"""Separate the native pocket-close delay from grip and release timing."""
import csv
from pathlib import Path
import sys

import numpy as np

from compare_slide_joints import capture
from compare_two_cell_slides import TABLE, expected
from compare_four_cell import xyz

SPAN = 1500
ITEMS = (0x2a95, 0x2a96, 0x2b0d, 0x2ba8)


def first_idle(rows, close):
    if rows[close][4] != 26 or rows[close][3] != 2:
        raise ValueError('Expected B during pocket clip')
    for t in range(close+1, close+32):
        if rows[t][4] != 26:
            if rows[t][4] != 12:
                raise ValueError('Unexpected clip on close')
            return t
    raise ValueError('Pockets did not close')


def movement(t, duration):
    age = t % 160
    buttons, clip, phase = expected(t+540, True, False, False)
    if age >= duration:
        buttons = 0
    if duration < 60 and 61 <= age < 82:
        clip = 12
    return buttons, clip, phase


def trial(capture_data, k, item, centre, control):
    rows, details, poses = (a[k*SPAN:(k+1)*SPAN] for a in capture_data)
    closes = [210, 470, 730] if control and k < 2 else [210, 470]
    idle = [first_idle(rows, t) for t in closes]
    start = idle[-1]+47
    if not all(23 <= t-c <= 26 for t, c in zip(idle, closes)):
        raise ValueError('Unexpected idle delay')
    if any(r[0] != item or r[:2] != d[:2] for r, d in zip(rows, details)):
        raise ValueError('Wrong item or sample')
    if control and not k:
        for t, row in enumerate(rows):
            buttons = 1024 if any(c-195 <= t < c-191 for c in closes) else (
                2 if any(c <= t < c+4 for c in closes) else 0)
            if any(row[7:9]) or row[2] != (TABLE if t < 260 else item) or row[3] != buttons:
                raise ValueError('Control changed furniture or inventory')
        return idle, poses
    if rows[138][2] != 0x7ffe or rows[398][2] != 0x7ffe:
        raise ValueError('Display failed')
    durations = [(0, 80, 80, 36, 46)[k]]*3 if control else (80, 36, 46)
    table, top = rows[start][7:9]
    if not table or not top or table == top:
        raise ValueError('Missing actors')
    x, y, z = centre
    for t in range(440):
        row = rows[start+t]
        buttons, clip, state = movement(t, durations[t//160])
        if (row[2:9] != (0x7ffe, buttons, clip, state, 2, table, top) or
                row[15] != 32768):
            raise ValueError(f'Grip input, pose or actors at {t}: {row[2:9]}')
        shift = 32 if 57 <= t < 217 or t >= 377 else 0
        base = xyz(row, 9)
        if (base[:2] != (x, y) or not z-32 <= base[2] <= z or
                (state == 2 and base[2] != z-shift) or xyz(row, 12) != (x, y+24, z+16-shift)):
            raise ValueError(f'Unexpected actor position at {t}')
    for t in range(470, 630):
        row = rows[start+t]
        buttons, clip, _ = expected(t+540, True, False, False)
        pocket = item if 474 <= t < 550 else TABLE if t >= 581 else 0x7ffe
        if row[2:5] != (pocket, buttons, clip) or (t >= 600 and any(row[7:9])):
            raise ValueError(f'Pickup at {t}')
    return idle, poses


def compare(root, run):
    control = run == 2083
    with (Path(__file__).resolve().parents[1]/'docs/tabletop-audit.csv').open(newline='') as src:
        items = [int(row['item'], 16) for row in csv.DictReader(src) if row['shape'] == '1']
    if len(items) != 20 or tuple(items[:4]) != ITEMS or len(set(items)) != 20:
        raise ValueError('Unexpected two-cell catalogue')
    peaks = np.zeros(6)
    delays = set()
    for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
        room = capture(root, inside, run, False, span=SPAN)
        town = capture(root, outside, run, True, span=SPAN)
        centre = (1280 if outside == 'D' else 1312, 112, 960)
        for k in range(5):
            try:
                item = items[col if control else 4*k+col]
                ai, a = trial(room, k, item, (256, 0, 352), control)
                bi, b = trial(town, k, item, centre, control)
                delays.update(j-i for i, j in zip(ai, bi))
                s, t = ai[-1]+47, bi[-1]+47
                delta = abs(a[s-47:s+440]-b[t-47:t+440])
                if not np.isfinite(delta).all():
                    raise ValueError('Missing pose')
                same = abs(a[s-30:s, :2]-b[s-30:s, :2]).max()
                if control and not k and (same < 1 or delta[7:].max() > .001):
                    raise ValueError('Plain pocket control did not reproduce the difference')
                peaks[:3] = np.maximum(peaks[:3], [same, delta[:7].max(), delta[7:47].max()])
                if k or not control:
                    if delta[47:, 4].max() > .003:
                        raise ValueError('Player root drift')
                    for tick in range(440):
                        pos = xyz(room[1][k*SPAN+s+tick], 2)
                        actual = xyz(town[1][k*SPAN+t+tick], 2)
                        if actual != (pos[0]+centre[0]-256, pos[1]+112, pos[2]+608):
                            raise ValueError(f'Player location at {tick}')
                        left = room[0][k*SPAN+s+tick]
                        right = town[0][k*SPAN+t+tick]
                        if abs(xyz(right, 9)[2]-xyz(left, 9)[2]-608) > .0001:
                            raise ValueError(f'Table travel at {tick}')
                    for h in (47, 207, 367):
                        grip = delta[h:h+112]
                        peaks[3:] = np.maximum(peaks[3:], [grip[:4, :2].max(),
                                                           grip[:, :2].max(), grip[:, 2:4].max()])
            except ValueError as exc:
                raise ValueError(f'R{run} {outside} trial {k}: {exc}') from exc
    print(run, 'native delays', delays, 'peak coordinate differences', peaks)
    if not delays <= {2, 3} or np.any(peaks > [2, .24, .001, .001, .002, .002]):
        raise ValueError('Pocket or grip comparison outside expected range')


if __name__ == '__main__':
    for run in (2083, 2084):
        compare(Path(sys.argv[1]), run)
