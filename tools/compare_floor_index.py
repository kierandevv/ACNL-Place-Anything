"""Audit ordinary villager goals and side-by-side floor index checks."""
import argparse
from pathlib import Path
import struct

import numpy as np

from compare_panel_routes import check
from compare_turn_pickup import read
from compare_villager_crossings import handling

STEP = struct.Struct('<3I6f')


def schedules(folder, run):
    rows = read(folder/f'Pa{run}.bin', 6000)
    if any(r[3] or r[4:7] != (32, 16, 16) or r[14] for r in rows[240:]):
        raise ValueError('Overlap, incomplete layout or dropped samples')
    raw = (folder/f'Walk{run}.bin').read_bytes() if rows[-1][7] else b''
    changed = stops = count = 0
    for t, actor, flag, x, z, gx, gz, tx, tz in STEP.iter_unpack(raw):
        count += 1
        if not 0 < t < len(rows) or not actor or flag > 3:
            raise ValueError('Invalid walk sample')
        if bool(flag & 2) != ((gx, gz) != (tx, tz)):
            raise ValueError('Inconsistent redirection')
        if flag & 2:
            changed += 1
        if flag == 3:
            stops += 1
            if int(gx/32) not in (39, 40, 43, 44) or int(gz/32) not in (25, 27, 29, 31):
                raise ValueError('Stop outside panel footprint')
    if (count, changed, stops) != (rows[-1][7], rows[-1][13], rows[-1][15]):
        raise ValueError('Missing walk rows')
    return count, changed, stops, sum(r[2] > 0 for r in rows)


def index(folder, run, i):
    rows = np.asarray(read(folder/f'Pa{run}.bin', 3200), dtype='<u4')
    if np.any(rows[:, 15]) or not 0 < rows[-1, 14] < rows[-1, 13]:
        raise ValueError('Mismatched decisions or missing comparison')
    for k in range(8):
        if check(rows[k*400:(k+1)*400], i, k, run) is None:
            raise ValueError('Incomplete detour or return')
    return rows[-1, 13:15]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', nargs=4, type=Path, help='0 1 2 3')
    parser.add_argument('push', nargs=8, type=Path, help='A B C D U V Y Z')
    args = parser.parse_args()
    for run in (1673, 1674):
        totals = np.sum([schedules(p, run) for p in args.panel], axis=0)
        print(f'R{run} updates, redirects, stops, nearby polls', totals)
    for run in (1675, 1677):
        old, new = np.sum([index(p, run, i) for i, p in enumerate(args.panel)], axis=0)
        print(f'R{run} {old} to {new} slot checks, reduction {1-new/old:.2%}')
    for run in (1676, 1678):
        results = []
        for i, folder in enumerate(args.push):
            data = np.asarray(read(folder/f'Pa{run}.bin', 1200), dtype='<u4')
            if np.any(data[:, 12]):
                raise ValueError('Collision decision mismatch')
            results.append(handling(data, i, run))
        print(f'R{run} moving throws, pushes, returns', np.sum(results, axis=0))


if __name__ == '__main__':
    main()
