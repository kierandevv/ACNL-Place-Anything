"""Check a lamp pickup saved with a second panel and its mount deferred."""
import argparse
from pathlib import Path

from compare_extra_pool import METHOD, check_building_run
from compare_mount_recovery import EMPTY, LAMPS, pickup_snapshot, read, snapshot


def check_scene(rows, i, run):
    lamp = LAMPS[i]
    for r in rows:
        if r[0] != METHOD or any(r[9:11]):
            raise ValueError(f'Unexpected restore result at {r[1]}')
    if run in (1992, 1995, 1997):
        if any(r[2:4] != (lamp, 31) or r[11] for r in rows):
            raise ValueError('Unexpected pocket, layout or input on restart')
        for t in (320, 1300):
            if rows[t][4:7] != (31, 16, 15) or rows[t][14].bit_count() != 31:
                raise ValueError(f'Incomplete cold restoration at {t}')
    else:
        if rows[320][2:7] != (EMPTY, 32, 32, 16, 16) or rows[350][11] != 2048:
            raise ValueError('Expected full row before Y')
        if rows[460][2:7] != (lamp, 31, 31, 16, 15):
            raise ValueError('Unexpected pickup')
        for t in range(940, 1200):
            r = rows[t]
            if (r[2:7] != (lamp, 31, 29, 15, 14) or not r[8] or
                    r[12:14] != (1424, 1008) or r[14].bit_count() != 29):
                raise ValueError(f'Expected deferred panel and lamp at {t}')
        if (rows[960][11], rows[1068][11], rows[1168][11]) != (8, 1, int(run == 1993)):
            raise ValueError('Wrong save inputs')
    if any(rows[670][4:7]) or rows[670][14] or rows[670][12:14] != (2096, 2144):
        raise ValueError('Layout failed to unload')


def check_continue(rows, i, run, generation):
    lamp = LAMPS[i]
    centre = 1424 << 16 | 1008
    cell = 44 << 16 | 31
    if rows[320][2:7] != (EMPTY, 32, 32, 16, 16) or rows[460][2:7] != (lamp, 31, 31, 16, 15):
        raise ValueError('Missing full row or pickup')
    if rows[670][14] or any(rows[670][4:7]):
        raise ValueError('Failed distance unload')
    if [rows[t][11] for t in (350, 960, 1068, 1130, 1168)] != [2048, 8, 1, 128, 1]:
        raise ValueError('Missing Save and Continue input')
    for t, r in enumerate(rows):
        if r[0] != generation + int(t >= 1203):
            raise ValueError(f'Wrong generation at {t}')
        if t >= 460 and r[2:4] != (lamp, 31):
            raise ValueError(f'Changed pocket or layout at {t}')
        if 940 <= t <= 1202:
            if (r[4:7] != (29, 15, 14) or r[14].bit_count() != 29 or not r[7] or
                    r[8:10] != (centre, cell)):
                raise ValueError(f'Missing occupied panel at {t}')
        if t >= 2000 and (r[4:7] != (31, 16, 15) or r[14].bit_count() != 31):
            raise ValueError(f'Failed recovery at {t}')
    if rows[1202][7] <= rows[940][7] or rows[1203][15] != 6:
        raise ValueError('Expected active waits and return to player control')
    if rows[1900][8] != (1504 << 16 | 1008):
        raise ValueError('Missing villager release')
    if run == 1996:
        checked, held = rows[1203][12:14]
        if not checked or checked != held or rows[1203][7]-rows[1202][7] < checked:
            raise ValueError('Incomplete coverage during the save transition')
        for r in rows[1203:1900]:
            # The list returns the first touching NPC, which may differ
            # from the walker positioned by the input driver.
            x, z = (r[10] >> 16)/8, (r[10] & 65535)/8
            if (r[4:7] != (29, 15, 14) or r[14].bit_count() != 29 or
                    r[8:10] != (centre, cell) or
                    not (1424-31.5 <= x < 1424+31.5 and 1008-31.5 <= z < 1008+31.5)):
                raise ValueError(f'Expected sustained contact at {r[1]}')
        if rows[1899][7] <= rows[1203][7]:
            raise ValueError('No retry after Save and Continue')
        ready = next(t for t in range(1900, 2300) if rows[t][4] == 31)
        print(i, 'transition checks', checked, 'ready after release', ready-1900)


def compare(root):
    for i in range(4):
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        initial = root/f'mount1983{i}/post'
        expected = pickup_snapshot(initial, i)
        for run, count in ((1991, 1), (1993, 2), (1992, 3)):
            cold = run == 1992
            rows = read(folder/f'Pa{run}.bin', 1400 if cold else 1200)
            check_scene(rows, i, run)
            post = root/f'mount{run}{i}/post'
            check_building_run(root, str(i), run, initial, post, count)
            if snapshot(post) != (snapshot(initial) if count == 1 else expected):
                raise ValueError(f'Unexpected ownership after R{run} profile {i}')
        for run in (1994, 1996):
            check_continue(read(folder/f'Pa{run}.bin', 2300), i, run, expected[1]-1)
            check_scene(read(folder/f'Pa{run+1}.bin', 1400), i, run+1)
            for trial in (run, run+1):
                post = root/f'mount{trial}{i}/post'
                check_building_run(root, str(i), trial, initial, post, 2+trial-run)
                if snapshot(post) != expected:
                    raise ValueError(f'Unexpected ownership after R{trial} profile {i}')
        print(i, 'unsaved control, both save paths and restarts passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
