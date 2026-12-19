"""Loaded ranch table movement with equipped tools on EUR WA Azahar."""
from pathlib import Path
import sys

import numpy as np

from compare_four_cell import xyz
from compare_grip_idle import SPAN, movement
from compare_slide_joints import capture
from compare_tools import TOOLS, VARIANTS
from compare_two_cell_slides import expected


def inventory(t, outside, lead=0):
    equipped = outside and 551 <= t < 1371
    tool = int(t >= 530 and not equipped)
    table = int(t < 138 or t+lead >= 1286)
    tv = int(260 <= t < 398 or t+lead >= 1179)
    return tool, table, tv


def slide(t, independent):
    buttons, clip, state = movement(t, (80, 36, 46)[t//160])
    if independent:
        if buttons & 1:
            buttons |= 512
        if clip in (161, 163):
            clip = 159
        state = 2
    return buttons, clip, state


def check(rows, extra, tool, equip, east, centre, lead=0, *, independent=False, mask=15):
    table, tv = rows[705-lead][7:9]
    if not table or not tv or table == tv:
        raise ValueError('Missing table or TV')
    x, y, z = centre
    for poll, (row, detail) in enumerate(zip(rows, extra, strict=True)):
        if row[0] != 0x2d31 or row[:2] != detail[:2] or detail[6] != tool:
            raise ValueError('Incorrect tool or TV')
        if (*detail[7:9], row[2]) != inventory(poll, equip, lead):
            raise ValueError(f'Pocket counts at {poll}')
        # Only the post-equipment approach and actions move earlier indoors.
        t = poll + lead
        if 705 <= t < 1145:
            q = t-705
            buttons, clip, state = slide(q, independent)
            if independent and detail[5] != mask:
                raise ValueError(f'Changed support footprint at {t}')
            if row[3:9] != (buttons, clip, state, 2, table, tv) or row[15] != 32768:
                raise ValueError(f'Grip or movement at {t}')
            shift = 32 if 57 <= q < 217 or q >= 377 else 0
            if (xyz(row, 12) != (x, y+24, z+16-shift) or
                    (state == 2 and xyz(row, 9) != (x, y, z if independent else z-shift))):
                raise ValueError(f'Attachment at {t}')
            step = 32 if not independent and (59 <= q < 219 or q >= 379) else 0
            if xyz(detail, 2) != (x + (16 if east else -16), y, z+47-step):
                raise ValueError(f'Player drift at {t}')
        if 1175 <= t < 1335:
            buttons, clip, _ = expected(t-165, True, False, False)
            if row[3:5] != (buttons, clip):
                raise ValueError(f'Pickup at {t}')
        if t >= 1335 and any(row[7:9]):
            raise ValueError('Stale actor')
        if 675 <= t < 1371:
            overlay = 0 if tool == 0x3361 else 3 if tool in VARIANTS or tool == 0x334d else 2
            clear = (706 <= t < 786 or 866 <= t < 925 or 1026 <= t < 1085 or
                     1176 <= t < 1206 or 1286 <= t < 1312)
            if detail[9] != (overlay if equip and not clear else 0):
                raise ValueError(f'Tool layer at {t}')
        if t >= 1371 and detail[9]:
            raise ValueError('Tool layer after stow')
        if poll in (550, 1370) and row[3] != ((16 if poll == 550 else 128) if equip else 0):
            raise ValueError('Missing equip or stow input')


def pair(room, town, tool, east, centre, lead=0):
    a, ref, pose = room
    b, path, actual = town
    check(a, ref, tool, False, east, (256, 0, 352), lead)
    check(b, path, tool, True, east, centre)
    for t in range(705, 1145):
        if abs(xyz(b[t], 9)[2]-xyz(a[t-lead], 9)[2]-608) > .0001:
            raise ValueError(f'Table travel at {t}')
    diff = abs(pose[:SPAN-lead]-actual[lead:])
    if not np.isfinite(diff).all():
        raise ValueError('Missing pose')
    peaks = np.zeros(5)
    for start, length in ((705, 82), (865, 61), (1025, 61)):
        start -= lead
        grip = diff[start+4:start+length]
        peaks = np.maximum(peaks, [grip[:, :2].max(), grip[:, 2:4].max(), grip[:, 4].max(),
                                   diff[start:start+4, :2].max(), 0])
    peaks[4] = max(diff[1181-lead:1207-lead, :4].max(), diff[1291-lead:1313-lead, :4].max())
    return peaks


def trial(data, k):
    return tuple(part[k*SPAN:(k+1)*SPAN] for part in data)


def compare(root):
    peaks = np.zeros(5)
    baseline = []
    aligned = np.zeros(5)
    for c, (i, j) in enumerate(('AB', 'CD', 'UV', 'YZ')):
        room = capture(root, i, 2087, False, span=SPAN, trials=7)
        town = capture(root, j, 2087, True, span=SPAN, trials=7)
        old = capture(root, j, 2085, True, span=SPAN, trials=7)
        matched = capture(root, i, 2088, False, span=SPAN, trials=7)
        east = c % 2
        centre = (1280 if j == 'D' else 1312, 112, 960)
        for k, tool in enumerate(TOOLS if c < 2 else VARIANTS):
            ref = trial(room, k)
            try:
                result = pair(ref, trial(town, k), tool, east, centre)
                early = trial(matched, k)
                current = trial(town, k)
                if (early[0][492][4], early[0][493][4], current[0][578][4], current[0][579][4]) != (26, 12, 20, 12):
                    raise ValueError('Unexpected idle anchors')
                aligned = np.maximum(aligned, pair(early, current, tool, east, centre, lead=86))
                peaks = np.maximum(peaks, result)
                if j == 'D' and k >= 2:
                    # Action 15 interrupted the shovel. Later trials inherited the actors.
                    interrupted = trial(old, k)[0]
                    if (not all(interrupted[705][7:9]) or not all(interrupted[-1][7:9]) or
                            (k == 2 and interrupted[707][4] != 21)):
                        raise ValueError('Missing original interruption')
                else:
                    baseline.append(pair(ref, trial(old, k), tool, east, centre)[0])
            except ValueError as exc:
                raise ValueError(f'{j} {k} {tool:04X}: {exc}') from exc
    if len(baseline) != 23 or sum(.23 < error < .24 for error in baseline) != 22:
        raise ValueError('Original tool layer difference missing')
    print('Previous peak', max(baseline), 'new peaks', peaks, 'aligned', aligned)
    if np.any(aligned > [.002, .002, .003, 12, .001]):
        raise ValueError('Unexpected pose after matching idle duration')
    if np.any(peaks > [.002, .42, .003, 12, .001]):
        raise ValueError('Unexpected equipped pose')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
