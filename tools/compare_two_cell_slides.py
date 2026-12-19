"""Verify two-cell model travel, actor commits, table cells and both pickups."""
import csv
import math
from pathlib import Path
import sys

from compare_eject import read
from compare_four_cell import phase, xyz

SPAN = 1220
TABLE = 0x29f0


def capture(root, lab, run):
    folder = root/f'azdense{lab}/user/sdmc/Vapecord'
    return tuple(read(folder/f'{name}{run}.bin', 5*SPAN) for name in ('Pa', 'Glide'))


def expected(t, far, independent, modifier):
    """Input, player clip and table phase at a specific gameplay sample."""
    if 540 <= t < (980 if far else 820):
        step, age = divmod(t-540, 160)
        pull = step == 1
        buttons = (513 if modifier else 1) if age < 80 else 0
        if 27 <= age < 36:
            buttons |= 0x80000000 if pull else 0x40000000
        clip = 159 if 2 <= age < 82 else 12
        if 29 <= age < 35:
            clip = 160 if pull else 162
        elif not independent and 35 <= age < 60:
            clip = 161 if pull else 163
        moving = not independent and 34 <= age < 57
        return buttons, clip, (5 if pull else 4) if moving else 2
    buttons = 2048 if 1010 <= t < 1014 or 1120 <= t < 1124 else 0
    clip = 12
    if 1012 <= t < 1042:
        clip = 167 if far else 166
    elif 1122 <= t < 1148:
        clip = 37
    return buttons, clip, phase(t, 138, 1121)


def check(rows, extra, item, centre, far, *, outside, independent, house_modifier=True):
    x, y, z = centre
    actors = rows[520][7:9]
    parent = extra[520][15]
    if not all(actors) or actors[0] == actors[1] or parent >= 48:
        raise ValueError('Missing attachment')
    for t, (row, detail) in enumerate(zip(rows, extra, strict=True)):
        if row[:2] != detail[:2] or row[0] != item:
            raise ValueError('Unexpected item or trace order')
        pocket = (TABLE if t < 138 or t >= 1121 else item if
                  260 <= t < 398 or 1014 <= t < 1090 else 0x7ffe)
        base, top = phase(t, 138, 1121), phase(t, 398, 1014)
        if t >= 520:
            buttons, clip, base = expected(t, far, independent, independent or (not outside and house_modifier))
            if row[3:5] != (buttons, clip):
                raise ValueError(f'Input or clip at {t}')
        if (row[2] != pocket or row[5:7] != (base, top) or
                row[7] != (actors[0] if base != 999 else 0) or
                row[8] != (actors[1] if top != 999 else 0)):
            raise ValueError(f'Wrong pocket or actor at {t}')
        if 520 <= t < 1014:
            moved = 597 <= t < 757 or (far and t >= 917)
            target = z-16 if moved else z+16
            if xyz(row, 12) != (x, y+24, target) or detail[13:16] != (0, 0, parent):
                raise ValueError(f'Wrong actor position, yaw or support at {t}')
            if independent and xyz(row, 9) != centre:
                raise ValueError(f'Support moved at {t}')
            if outside:
                shifted = not independent and (574 <= t < 734 or (far and t >= 894))
                if detail[5] != (60 if shifted else 15):
                    raise ValueError(f'Wrong occupied cells at {t}')
        if outside and t >= 1121 and detail[5]:
            raise ValueError('Table cells retained after pickup')


def travel(room, town, centre, far, independent):
    peak = 0
    for t in range(520, 980):
        a, b = room[t], town[t]
        ref = tuple(v-o for v, o in zip(xyz(a, 10), (256, 0, 352)))
        pos = tuple(v-o for v, o in zip(xyz(b, 10), centre))
        if not math.dist(ref, pos) <= .0003 or ref[:2] != (0, 24):
            raise ValueError(f'Incorrect model path at {t}')
        if t in (520, 576, 597, 736, 757, 896, 917, 979):
            target = -16 if 597 <= t < 757 or (far and t >= 917) else 16
            if ref[2] != target:
                raise ValueError(f'Incorrect model endpoint at {t}')
        peak = max(peak, math.dist(ref, pos))
        player = ((-16 if far else 16, 0, 47) if independent else
                  tuple(v-o for v, o in zip(xyz(a, 2), (256, 0, 352))))
        if not math.dist(player, tuple(v-o for v, o in zip(xyz(b, 2), centre))) <= .001:
            raise ValueError(f'Player drift at {t}')
    return peak


def interruption(rows, extra, lab):
    # Preserve failures as controls. Later D fixtures still contain the
    # original table, so none of that boot can prove successful pickups.
    if lab == 'B':
        rows, extra = rows[4*SPAN:], extra[4*SPAN:]
        if (rows[574][4:7] != (162, 2, 2) or extra[574][5] != 15 or
                xyz(rows[600], 9) != (1312, 112, 960) or
                xyz(rows[780], 9) != (1312, 112, 992) or
                xyz(rows[960], 9) != (1312, 112, 960)):
            raise ValueError('Expected refused push followed by pull and push')
    elif (rows[700][3] != 1 or rows[700][15] != 32768 or rows[710][15] != 41126 or
          any(r[4] != 12 or r[5:7] != (2, 2) for r in rows[702:SPAN]) or
          any(r[5] != 60 for r in extra[702:SPAN])):
        raise ValueError('Expected interrupted pull with unchanged table')
    if any(r[2] != 0x7ffe or r[7:9] != rows[520][7:9] for r in rows[520:SPAN]):
        raise ValueError('Lost an actor during interrupted trial')


def compare(root):
    with (Path(__file__).resolve().parents[1]/'docs/tabletop-audit.csv').open(newline='') as src:
        items = [int(r['item'], 16) for r in csv.DictReader(src) if r['shape'] == '1']
    if len(items) != 20 or len(set(items)) != 20:
        raise ValueError('Unexpected two-cell catalogue')
    for run in (2062, 2063, 2064, 2065):
        independent, far = run < 2064, run % 2 == 0
        peak = 0
        for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
            house = capture(root, inside, 2062 if far else 2063)
            town = capture(root, outside, run)
            repeat = None
            if run == 2064 and outside in 'BD':
                interruption(*town, outside)
                repeat = capture(root, outside, 2066)
            centre = (1280 if outside == 'D' else 1312, 112, 960)
            for trial in range(5):
                item = items[4*trial+col]
                window = slice(trial*SPAN, (trial+1)*SPAN)
                a, ref = (r[window] for r in house)
                source = repeat if repeat and (outside == 'D' or trial == 4) else town
                b, path = (r[window] for r in source)
                try:
                    check(a, ref, item, (256, 0, 352), far, outside=False, independent=False)
                    check(b, path, item, centre, far, outside=True, independent=independent)
                    # A far pickup faces south in the room and north across
                    # the stationary table outdoors. Mirror the Z axis only.
                    for t in range(520, SPAN):
                        yaw = (32768-a[t][15]) & 0xffff if far and independent and t >= 980 else a[t][15]
                        if b[t][15] != yaw:
                            raise ValueError(f'Player heading at {t}')
                    peak = max(peak, travel(ref, path, centre, far, independent))
                except ValueError as exc:
                    raise ValueError(f'R{2066 if source is repeat else run} {outside} {item:04X}: {exc}') from exc
        print(run, len(items), 'items, peak model error', peak)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
