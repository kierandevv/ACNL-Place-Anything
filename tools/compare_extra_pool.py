"""Check optional Hardware32 model memory against the single-pool baseline."""
import argparse
import struct
from pathlib import Path

from compare_mount_recovery import snapshot
from compare_turn_pickup import read

METHOD = 0x82d144
PRIMARY = 744 * 1024
EXTRA = 396 * 1024
RESERVE = 128 * 1024


def check(rows, run, extra=EXTRA, *, initial_pairs=16):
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
            if not enabled or r[9] != PRIMARY + extra or r[11] < RESERVE:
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
            pairs = initial_pairs if n == 0 else 16
            if (r[4:7] != (2*pairs, pairs, pairs) or
                    r[14] != (1 << (2*pairs))-1 or not r[10]):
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


def check_building_run(root, profile, run, start, post, advances=None):
    log = (root/f'wall{run}{profile}.log').read_text(errors='replace')
    prefix = 'LayeredFS replacement file in use for /Strc/'
    paths = {line.split(prefix, 1)[1] for line in log.splitlines() if prefix in line}
    if len(paths) != 318 or 'UnmappedAccess' in log or 'Exception Type' in log:
        raise ValueError('Missing custom models or emulator memory error')
    seed = (start/'garden_plus.dat').read_bytes()
    saved = (post/'garden_plus.dat').read_bytes()
    # Native startup writes even without Save and Quit. These fixtures
    # advance once on opening, twice with a save and again on cold boot.
    if advances is None:
        advances = (1, 1, 2, 3)[run-1970]
    if int.from_bytes(saved[:4], 'little') != int.from_bytes(seed[:4], 'little') + advances:
        raise ValueError('Unexpected native save counter')
    records = saved[0x4be88:0x4bf50]
    kinds = {kind for kind, x, z in struct.iter_unpack('<HBB', records)}
    if (saved[0x4be84] != 50 or records != seed[0x4be88:0x4bf50]
            or len(kinds) != {'B': 26, 'C': 40}.get(profile, 32)):
        raise ValueError('Wrong building layout or modified structure')


def buildings(root):
    for i in '0123BC':
        start = root/f'extra{i}' if i in 'BC' else root/f'mount1917{i}/pre'
        before = snapshot(start)
        pieces, links = before[2:]
        if (len(pieces) != 32 or len(links) != 16 or len(set(links.values())) != 16
                or any(pieces[parent][0] != 0x2fe3 for parent in links.values())
                or len({pieces[child][0] for child in links}) != (1 if i in '01' else 16)):
            raise ValueError('Unexpected panel or lamp fixture')
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        for run in range(1970, 1974):
            post = root/f'mount{run}{i}/post'
            try:
                # Same driver and timing as R1964-67 with LayeredFS enabled.
                rows = read(folder/f'Pa{run}.bin', 1580 if run == 1972 else 1600)
                opening = check(rows, run-6)
                check_building_run(root, i, run, start, post)
                if snapshot(post) != before:
                    raise ValueError('Inventory, generation or layout changed')
            except ValueError as error:
                raise ValueError(f'R{run} profile {i}: {error}') from error
            print(run, i, rows[320][4], opening)
    print('Six controls, 18 house returns and six custom-building cold saves passed')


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
    parser.add_argument('--buildings', action='store_true', help='Check R1970-73 instead')
    args = parser.parse_args()
    (buildings if args.buildings else compare)(args.root)
