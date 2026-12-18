"""Verify competing native fruit, diagonal furniture and corner pickup captures."""
import argparse
import csv
from pathlib import Path
import sys

from compare_display import ROW
from compare_drag import value


def read(path, count):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != count or any(r[1] != i for i, r in enumerate(rows)):
        raise ValueError(f'Incomplete trial in {path}')
    return rows


def ground(rows, feet, close):
    mask = 1 << (17 if feet else 12)
    pick_fruit = feet or close
    actor = rows[532][13]
    if not actor or rows[532][14] != mask or rows[532][5] != 32768:
        raise ValueError('Missing fruit or furniture')
    for start in ([532] if feet else [532, 662]):
        if value(rows[start][11]) % 32 != (10 if close or start == 662 else 15):
            raise ValueError('Unexpected approach')
        for t, r in enumerate(rows[start:start+100]):
            fruit = pick_fruit == (start == 532)
            item, contact, idle = (0x2001, 8, 29) if fruit else (0x2a6c, 1, 28)
            fruit_gone = t >= 8 if fruit else start == 662
            actor_gone = start == 662 if fruit else t >= 8
            if (r[2] != (item if t >= contact else 0x7ffe) or
                    r[4] != (37 if 2 <= t < idle else 12) or r[8] or
                    r[13] != (0 if actor_gone else actor) or r[14] != (0 if fruit_gone else mask)
                    or r[15] != (2048 if t < 4 else 0)):
                raise ValueError(f'Wrong target or timing at {start+t}')
    return 'fruit' if pick_fruit else 'furniture'


def corner(rows, closed):
    start = rows[1052]
    x, z = value(start[10]), value(start[11])-31
    points = [(16, -16), (32, -32), (-32, 0)]
    if closed:
        points.append((-32, 32))
    for (dx, dz), k in zip(points, (6, 8, 12, 14)):
        if (value(start[k])-x, value(start[k+1])-z) != (dx, dz):
            raise ValueError('Wrong obstacle position')
    for t, r in enumerate(rows[1052:1152]):
        if (r[0] != (15 if closed else 7 if t < 8 else 3) or
                r[2] != (0x7ffe if closed or not t else 0x2a6c) or
                r[4] != (37 if not closed and 2 <= t < 28 else 12) or r[3] == 42):
            raise ValueError(f'Wrong corner pickup at +{t}')
    return 'blocked' if closed else 'furniture'


def full(rows, top):
    actor = rows[532][9]
    if not actor or bool(rows[532][13]) != top:
        raise ValueError('Missing target or unexpected table')
    for t in range(532, 1100):
        r = rows[t]
        message = 533 <= t < 672
        if (r[2] != 0x2001 or r[9] != actor or r[12] != 2 or r[4] != 12
                or r[3] != (41 if message else 6) or r[8]
                or (message and r[14]) or bool(r[13]) != top):
            raise ValueError(f'Full-pocket message or ownership differs at {t}')
    for dt, r in enumerate(rows[1122:1222]):
        contact = 4 if top else 1
        clip = 167 if top else 37
        if (r[2] != (0x7ffe if dt < contact else 0x2ba3)
                or r[4] != (clip if 2 <= dt < (32 if top else 28) else 12)
                or r[9] != (actor if dt < contact+7 else 0) or bool(r[13]) != top):
            raise ValueError(f'Failed recovery after freeing a pocket at +{dt}')
    return 'message'


def compare(case, house, town):
    obstacle = case in ('open', 'closed')
    if case.startswith('full'):
        count, starts = 1320, (532, 1122)
    elif obstacle:
        count, starts = 1280, (1052,)
    else:
        count, starts = 800, (532,) if case.startswith('feet') else (532, 662)
    trials = [read(p, count) for p in (house, town)]
    for rows in trials:
        if case.startswith('full'):
            result = full(rows, case.startswith('full-top'))
        elif obstacle:
            result = corner(rows, case == 'closed')
        else:
            result = ground(rows, case.startswith('feet'), case == 'close')
    for start in starts:
        if any(trials[0][t][5] != trials[1][t][5] for t in range(start, start+100)):
            raise ValueError(f'Facing differs for {case}')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    cases = ('feet-left', 'feet-right', 'edge', 'close', 'open', 'closed',
             'full-top-east', 'full-top-west', 'full-floor-east', 'full-floor-west')
    for case in cases:
        parser.add_argument('--'+case, nargs=2, type=Path, required=True, metavar=('HOUSE', 'TOWN'))
    args = vars(parser.parse_args())
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('layout', 'first pickup'))
    for case in cases:
        writer.writerow((case, compare(case, *args[case.replace('-', '_')])))
