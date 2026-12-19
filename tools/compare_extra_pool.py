"""Check optional Hardware32 model memory against the single-pool baseline."""
import argparse
from pathlib import Path

from compare_mount_recovery import snapshot
from compare_turn_pickup import read

METHOD = 0x82d144
PRIMARY = 744 * 1024
EXTRA = 396 * 1024
RESERVE = 128 * 1024


def check(rows, run):
    enabled = run in (1965, 1966, 1967)
    doors = run == 1966
    cap = 16 if run == 1969 else 32
    points = (320, 640, 960, 1320) if doors else (320, 900, 1560)
    for t, r in enumerate(rows[:1350] if doors else rows):
        if r[:4] != (METHOD if enabled else 0, t, cap, 32):
            raise ValueError(f'Unexpected pool, cap or layout at {t}')
        if r[4] > cap or r[14].bit_count() > cap:
            raise ValueError(f'Actor limit exceeded at {t}')
        if r[10]:
            if not enabled or r[9] != PRIMARY + EXTRA or r[11] < RESERVE:
                raise ValueError(f'Unexpected allocation or stage pressure at {t}')
        elif r[15] or r[9] > PRIMARY:
            raise ValueError(f'Unowned second heap at {t}')
    for n, t in enumerate(points):
        r = rows[t]
        if doors and r[12] != n:
            raise ValueError(f'Missed house exit at {t}')
        if not doors and r[12:14] != (1328, 976):
            raise ValueError(f'Wrong return position at {t}')
        if enabled:
            if r[4:7] != (32, 16, 16) or r[14] != 0xffffffff or not r[10]:
                raise ValueError(f'Incomplete dense layout at {t}')
        elif cap == 32:
            if r[4:7] != (24, 12, 12) or r[7] >= 96000 or r[9] != PRIMARY:
                raise ValueError(f'Unexpected single-pool baseline at {t}')
        elif r[4] != cap or r[14].bit_count() != cap:
            raise ValueError(f'Unexpected capped layout at {t}')
    if doors:
        if rows[1350][13] != 8 or rows[1458][13] != 1:
            raise ValueError('Save and Quit input missing')
    else:
        for t in (540, 1100):
            r = rows[t]
            if any(r[4:7]) or r[14] or r[12:14] != (2096, 2144):
                raise ValueError(f'Failed distance unload at {t}')
    return min((r[11] for r in rows if r[10]), default=None)


def compare(root):
    openings = []
    for i in range(4):
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        before = snapshot(root/f'mount1917{i}/pre')
        if len(before[2]) != 32 or len(before[3]) != 16:
            raise ValueError('Missing panel layout')
        for run in range(1964, 1970):
            rows = read(folder/f'Pa{run}.bin', 1580 if run == 1966 else 1600)
            try:
                opening = check(rows, run)
                if opening is not None:
                    openings.append(opening)
                if snapshot(root/f'mount{run}{i}/post') != before:
                    raise ValueError('Inventory, generation or layout changed')
            except ValueError as error:
                raise ValueError(f'R{run} profile {i}: {error}') from error
    print('Four controls, eight fallback boots, twelve house returns and four cold saves passed')
    print('Smallest sampled stage opening with the extra pool:', min(openings))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
