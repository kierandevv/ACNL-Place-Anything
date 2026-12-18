"""Replay the EUR angle tables for paired fractional reach measurements."""
import argparse
import math
from pathlib import Path
import struct
import sys

import verify
from compare_distance import trials, outcome
from compare_reach import position


def single(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def rotate(code, dx, dz):
    """Resolve a displacement through the same fixed-angle and float tables."""
    x, z = abs(dx), abs(dz)
    if not x or not z:
        return dx, dz
    ratio = int(single(min(x, z)/max(x, z))*1024)
    angle, = struct.unpack_from('<H', code, 0x975404-0x100000+2*ratio)
    if x > z:
        angle = 16384-angle
    if dz < 0:
        angle = 32768-angle
    if dx < 0:
        angle = -angle
    index, fraction = divmod(angle & 65535, 256)
    s, c, ds, dc = struct.unpack_from('<4f', code, 0x8A1260-0x100000+16*index)
    distance = single(math.sqrt(single(single(dx*dx)+single(dz*dz))))
    return (single(distance*single(s+ds*fraction/256)),
            single(distance*single(c+dc*fraction/256)))


def replay(code, cases, polls):
    # Predict every step from the starting position. Do not feed later
    # captured positions back into the prediction.
    count = 0
    peak = 0
    for (side, depth), rows in cases.items():
        if not (31 < depth <= 32 and abs(side) <= 14):
            continue
        if outcome(rows) == 'idle':
            raise ValueError(f'No reach at {side}, {depth}')
        x, z = position(rows[0])
        px, pz = rows[0][6:8]
        steps = 10 if polls == 9 else 6 if outcome(rows) == 'use' else 7
        for i in range(steps):
            dx, dz = rotate(code, -x, 31-z)
            weight = single(1/(10-i))
            x = single(px+x+single(dx*weight))-px
            z = single(pz+z+single(dz*weight))-pz
            actual_x, actual_z = position(rows[i+1])
            peak = max(peak, abs(actual_x-x), abs(actual_z-z))
            count += 1
    return count, peak


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('house', type=Path)
    parser.add_argument('town', type=Path)
    parser.add_argument('--long', action='store_true')
    args = parser.parse_args()
    code = verify.extract(args.game.read_bytes())
    verify.verify(code)
    item, polls = (0x2b39, 9) if args.long else (0x2b22, 5)
    failed = False
    for scene, path in (('house', args.house), ('town', args.town)):
        cases = trials(path, item, polls, scene == 'town')
        count, peak = replay(code, cases, polls)
        print(f'{scene} {count} steps, maximum coordinate error {peak:.9f}')
        failed |= not count or peak > .001
    sys.exit(int(failed))
