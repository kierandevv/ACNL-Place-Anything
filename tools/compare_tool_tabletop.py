"""Check tool-layer handoffs while sliding just the TV on a ranch table."""
from pathlib import Path
import sys

import numpy as np

from compare_four_cell import xyz
from compare_grip_idle import SPAN, first_idle
from compare_slide_joints import capture
from compare_tool_slides import check, trial
from compare_tools import TOOLS, VARIANTS


def verify_slide(room, control, equipped, tool, east, centre, matched=False, alternate=False):
    lead = 579-first_idle(control[0], 470) if matched else 0
    for outside, data in enumerate((control, equipped)):
        rows, details, poses = data
        offset = 0 if outside else lead
        shifted = alternate and not outside
        origin = (centre[0]-32, *centre[1:]) if shifted else centre
        check(rows, details, tool, outside, east or shifted, origin, offset,
              independent=True, mask=5 if shifted else 15)
        if not np.isfinite(poses).all() or abs(poses[705-offset:1145-offset, 4]).max() > .001:
            raise ValueError('Unexpected player root motion')
        link = details[705-offset][15]
        if link >= 38:
            raise ValueError('Missing parent')
        for t in range(705, 1145):
            ref = np.subtract(xyz(room[1][t], 10), (256, 0, 352))
            pos = np.subtract(xyz(details[t-offset], 10), origin)
            if np.linalg.norm(pos-ref) > .0003 or details[t-offset][15] != link:
                raise ValueError(f'Model travel or parent at {t}')
    diff = abs(control[2][:SPAN-lead]-equipped[2][lead:])
    peaks = np.zeros(4)
    for t, duration in ((705, 82), (865, 61), (1025, 61)):
        t -= lead
        grip = diff[t+4:t+duration]
        peaks = np.maximum(peaks, [grip[:, :2].max(), grip[:, 2:4].max(),
                                   diff[t:t+4, :2].max(), 0])
    peaks[3] = max(diff[1181-lead:1207-lead, :4].max(), diff[1291-lead:1313-lead, :4].max())
    return peaks


def compare(root, runs=(2089, 2090, 2091)):
    for run in runs:
        results = []
        for col, (i, j) in enumerate(('AB', 'CD', 'UV', 'YZ')):
            room = capture(root, i, 2087, False, span=SPAN, trials=7)
            control = capture(root, i, run, True, span=SPAN, trials=7)
            equipped = capture(root, j, min(run, 2090), True, span=SPAN, trials=7)
            centre = (1280 if j == 'D' else 1312, 112, 960)
            for k, tool in enumerate(TOOLS if col < 2 else VARIANTS):
                try:
                    if run == 2089 and i == 'A' and k == 4:
                        # The control never displayed the table. Check the
                        # refusal separately and repeat this pair in R2090.
                        rows, detail, _ = trial(control, k)
                        if any(any(r[7:9]) or d[8] != 1 for r, d in zip(rows, detail)):
                            raise ValueError('Expected retained table after refusal')
                        check(*trial(equipped, k)[:2], tool, True, False, centre, independent=True)
                        continue
                    bare = trial(control, k)
                    if run == 2090 and i == 'U' and k == 3:
                        # The table shifted west one tile. This puts the
                        # stationary player on its east end, reversing reach.
                        east = capture(root, 'Z', run, True, span=SPAN, trials=7)
                        extra = verify_slide(trial(room, k), bare, trial(east, k), tool,
                                             True, centre, alternate=True)
                        if np.any(extra > [.002, .65, 12, .001]):
                            raise ValueError('Alternate placement motion')
                        bare = trial(capture(root, i, 2089, True, span=SPAN, trials=7), k)
                    results.append(verify_slide(trial(room, k), bare, trial(equipped, k),
                                                tool, col % 2, centre, run == 2091))
                except ValueError as exc:
                    raise ValueError(f'R{run} {i}/{j} {tool:04X}: {exc}') from exc
        peaks = np.max(results, axis=0)
        print(run, len(results), 'pairs, grip hands/feet, entry hands and pickup peaks', peaks)
        if run == 2089:
            if sum(.76 < diff[0] < .78 for diff in results) != 25:
                raise ValueError('Missing original tool-layer interruption')
        elif np.any(peaks > [.002, .002 if run == 2091 else .65, 12, .001]):
            raise ValueError('Unexpected equipped motion')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
