"""Verify moving fluorescent switch traces on EUR Welcome amiibo 1.5."""
import argparse
from pathlib import Path

from check_cluster_walk import ROW, verify_recovery
from check_lamp_switch import shade
from check_paired_lights import fixture, point

TAPS = (465, 705, 945)


def trace(root, run, lab, item):
    data, files = fixture(root, 1, (0x2a77, item))
    verify_recovery(root, run, lab, root/f'multi6122{lab}', data, files, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{run} {lab} incomplete route')
    index = 'ABCDUVYZ'.index(lab)
    for t in range(190, 1110):
        r = rows[t]
        phase = (t-465) % 240
        start = 3+7*((t-465)//240)
        on = int(t >= 465 and phase < 120)
        held = int(t >= 220 and (t-220) % 120 < 4)
        if t >= 465 and start <= phase < start+50:
            held = 0x40000000 if phase < start+25 else 0x80000000
        if (r[:3] != (index, rows[0][1]+t, 0 if index >= 4 else 3)
                or r[4] != held or r[46] >> 24 != 22 or not r[10] or not r[20]
                or r[14:17] != (1, 1, 2) or r[24:27] != (on, on, 2) or r[54] != item):
            raise ValueError(f'{run} {lab} scene or input at {t}')
    return rows


def check(root, room, town, item, revised):
    house = trace(root, 6127, room, item)
    old = trace(root, 6127, town, item)
    new = trace(root, revised, town, item)
    for t in range(190, 1110):
        a, b, c = house[t], old[t], new[t]
        x, y, z = point(a, 5)
        pos = point(c, 5)
        gain = point(house[t-1], 56)[1]
        if (not shade(a) == shade(b) == shade(c) or not a[31] == b[31] == c[31]
                or a[9] != c[9] or b[5:8] != c[5:8] or b[9] != c[9]
                or max(abs(pos[0]-x-1088), abs(pos[1]-y-112), abs(pos[2]-z-608)) > .001):
            raise ValueError(f'{town} movement or animation at {t}')
        if (b[32:35] != c[32:35] or b[36:45] != c[36:45] or not c[32]
                or point(c, 33)[:2] != (1360, 136) or point(c, 36)[0] != 100
                or abs(point(c, 38)[0]-.32*(1+gain)) > .00001):
            raise ValueError(f'{town} light strength at {t}')
    for cycle, tap in enumerate(TAPS):
        for offset, target in ((12+7*cycle, 912), (51+7*cycle, 944)):
            t = tap+offset
            start = point(new[t-1], 33)[2]
            expected_start = 921.6 if target == 912 and cycle else 912
            if abs(start-expected_start) > .001:
                raise ValueError(f'{town} unexpected initial pivot at {t}')
            if ((point(new[t], 5)[2] > 928) != (target == 944)
                    or (point(new[t-1], 5)[2] > 928) == (target == 944)):
                raise ValueError(f'{town} missed crossing at {t}')
            for j in range(1, 13):
                actual = point(new[t+j-1], 33)[2]
                if abs(actual-(start+(target-start)*j/12)) > .001:
                    raise ValueError(f'{town} uneven handoff at {t}+{j-1}')
            first = [abs(point(rows[t], 33)[2]-point(rows[t-1], 33)[2])
                     for rows in (old, new)]
            if target == 912 and cycle and first[0] <= 6:
                raise ValueError(f'{town} missing original jump at {t}')
            print(f'{town} {t} first step {first[0]:.3f} -> {first[1]:.3f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    check(args.root, 'B', 'V', 0x2c7e, 6128)
    check(args.root, 'C', 'Y', 0x2faa, 6128)
