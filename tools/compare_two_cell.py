"""Measure two-cell furniture turns from each end on the ranch table in Azahar."""
import csv
import math
from pathlib import Path
import sys

from compare_eject import read
from compare_four_cell import SPAN, turn_sample, verify, xyz


def capture(root, lab, run):
    folder = root/f'azdense{lab}/user/sdmc/Vapecord'
    count = 1 if run == 2058 else 5
    return tuple(read(folder/f'{prefix}{run}.bin', count*SPAN) for prefix in ('Pa', 'Arc'))


def check_path(room, town, centre, end):
    peak = 0
    for t in range(520, 710):
        a, b = xyz(room[t], 11), xyz(town[t], 11)
        # The actor stays at the old cell until the turn ends. Measure the
        # moving model independently so a stationary model cannot pass.
        offset = tuple(v-o for v, o in zip(a, (256, 0, 352)))
        angle = turn_sample(t, end)[3]*math.tau/65536
        target = (16*math.sin(angle), 24, 16*math.cos(angle))
        if not math.dist(offset, target) <= .002:
            raise ValueError(f'Unexpected indoor arc at {t}')
        if t < 569 or 581 <= t <= 648 or t >= 661:
            expected = (16*end, 24, 0) if 581 <= t <= 648 else (0, 24, 16)
            if offset != expected:
                raise ValueError(f'Wrong turn endpoint at {t}')
        distance = math.dist(offset, tuple(v-o for v, o in zip(b, centre)))
        if not distance <= .001:
            raise ValueError(f'Model drift at {t}: {distance}')
        peak = max(peak, distance)
    return peak


def check_refusal(rows):
    # The driver replaced the retained table with 2E96, which landed on the floor.
    if (any(r[0] != 0x2e96 or r[5] != 999 or r[7] for r in rows) or
            any(r[2] != 0x29f0 for r in rows[:260]) or
            any(r[2] != 0x2e96 for r in rows[711:800]) or
            any(r[4] != 37 for r in rows[712:738]) or
            any(r[6] != 6 for r in rows[711:718])):
        raise ValueError('Unexpected 2E96 floor result after table refusal')


def compare(root):
    with (Path(__file__).resolve().parents[1]/'docs/tabletop-audit.csv').open(newline='') as src:
        items = [int(r['item'], 16) for r in csv.DictReader(src) if r['shape'] == '1']
    if len(items) != 20 or len(set(items)) != 20:
        raise ValueError('Expected 20 two-cell items')
    for run, end in ((2054, -1), (2056, 1)):
        for independent in (True, False):
            peak = 0
            for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
                house = capture(root, inside, run)
                town = capture(root, outside, run if independent else run+1)
                for trial in range(5):
                    top = items[4*trial+col]
                    window = slice(trial*SPAN, (trial+1)*SPAN)
                    a, ref = (log[window] for log in house)
                    verify(a, 0x29f0, (256, 0, 352), 24, angles=ref, modifier=True, end=end, top=top)
                    cases = [(outside, *(log[window] for log in town))]
                    if run == 2054 and not independent and top == 0x2e96:
                        check_refusal(cases[0][1])
                        cases = [(lab, *capture(root, lab, 2058)) for lab in 'BDVZ']
                    for lab, b, arc in cases:
                        centre = (1280 if lab == 'D' else 1312, 112, 960)
                        try:
                            verify(b, 0x29f0, centre, 24, angles=arc, independent=independent,
                                   modifier=independent, end=end, top=top)
                            peak = max(peak, check_path(ref, arc, centre, end))
                            for t in range(520, SPAN):
                                if a[t][15] != b[t][15] or a[t][4] != b[t][4]:
                                    raise ValueError(f'Player yaw or clip at {t}')
                        except ValueError as e:
                            raise ValueError(f'{top:04X} {lab} {end=} {independent=}: {e}') from e
            print('West' if end < 0 else 'East', 'independent' if independent else 'whole',
                  len(items), 'items, peak model error', peak)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
