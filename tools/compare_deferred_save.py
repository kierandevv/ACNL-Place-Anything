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
    if run == 1992:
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
        print(i, 'unconfirmed control, deferred save and restart passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
