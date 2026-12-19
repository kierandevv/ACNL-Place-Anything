"""Measure player contact beside panels in R1956-58 and R1961-63, EUR WA Azahar."""
import argparse
import math
from pathlib import Path
import struct

from compare_turn_pickup import read


def position(row):
    return struct.unpack('<4f', struct.pack('<4I', *row[9:13]))


def inspect(rows, run, i):
    vertical = run >= 1961
    loaded = run in (1957, 1958, 1962, 1963)
    direction = 1 if i % 2 else -1
    if vertical:
        x, z = (1264, 1296, 1392, 1424)[i], 1040
        direction = -1
        held = 1 << 30
    else:
        x, z = (1328 if direction < 0 else 1360), (944 if i < 2 else 880)
        held = 1 << (29 - i % 2)
    attempts = discontinuous = silent = crossed = overlap = close = 0
    minimum, maximum = 32, 0
    for start in (300, 750, 1200):
        window = rows[start:start+145]
        actor = window[0][8]
        _, _, ax, az = position(window[0])
        if not actor or (ax, az) != (x, z):
            raise ValueError(f'Missing starting villager at {start}')
        previous = ax, az
        jumps = entered = walked = approached = False
        for k, r in enumerate(window):
            if r[0] != (held if k < 90 else 0) or r[8] != actor:
                raise ValueError('Input or actor changed')
            if loaded and run != 1957 and r[4:7] != (32, 16, 16):
                raise ValueError('Incomplete loaded layout')
            if not loaded and any(r[4:7]):
                raise ValueError('Unexpected actor in control')
            minimum, maximum = min(minimum, r[4]), max(maximum, r[4])
            px, pz, nx, nz = position(r)
            if not all(math.isfinite(f) for f in (px, pz, nx, nz)):
                raise ValueError('Invalid position')
            if not k:
                expected = (x, z-direction*32) if vertical else (x-direction*32, z)
                if math.dist((px, pz), expected) > 2:
                    raise ValueError(f'Unexpected approach at {start}')
            if k < 90 and math.dist((px, pz), (nx, nz)) < 31:
                approached = True
            jumps |= math.dist(previous, (nx, nz)) > 8
            previous = nx, nz
            inside = int(nx/32) in (39, 40, 43, 44) and int(nz/32) in (25, 27, 29, 31)
            if r[2] != int(inside) or r[3] < r[2]:
                raise ValueError('Inconsistent footprint sample')
            entered |= inside
            walked |= r[13] >= start
            overlap += r[3]
        if jumps:
            discontinuous += 1
            continue
        attempts += 1
        close += approached
        silent += not walked
        crossed += entered
    if run == 1957 and minimum < 24:
        raise ValueError('Incomplete primary pool test')
    if loaded and overlap:
        raise ValueError(f'Villager entered a panel cell in {run}, profile {i}')
    return attempts, discontinuous, silent, crossed, overlap, close, minimum, maximum


def compare(root):
    print("run continuous jumps no_walk entered overlap_samples close min_ready max_ready")
    no_walk = {False: 0, True: 0}
    for run in (1956, 1957, 1958, 1961, 1962, 1963):
        results = []
        for i in range(4):
            folder = root/f'azdense{i}/user/sdmc/Vapecord'
            results.append(inspect(read(folder/f'Pa{run}.bin', 1600), run, i))
        total = [sum(col) for col in zip(*results)]
        if run in (1958, 1962, 1963):
            if total[0] < 8:
                raise ValueError('Insufficient continuous panel approaches')
            no_walk[run >= 1961] += total[2]
        if not total[5] or (run in (1956, 1961) and not total[3]):
            raise ValueError('Missing continuous trials or control crossings')
        print(run, *total[:6], min(r[6] for r in results), max(r[7] for r in results))
    if not all(no_walk.values()):
        raise ValueError('Missing callback-free approaches on one axis')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
