"""Check walking routes around 16 lit panels and after each Y pickup."""
import argparse
from pathlib import Path

import numpy as np

from compare_turn_pickup import read


def check(rows, i, k, run):
    x = 1296 if i%2 == 0 else 1392
    start, goal = (912, 976) if k%2 else (976, 912)
    lamp = (0x2a0a, 0x2a0a, 0x2d77, 0x2d0a)[i]
    first, second = (4, 6) if run != 1667 else (8, 16)
    phase = 0 if k < first else 1 if k < second else 2
    counts = ((32, 16, 16), (31, 16, 15), (30, 15, 15))[phase]
    if np.any(rows[:, 0] != k) or np.any(rows[110:350, 4:7] != counts):
        raise ValueError('Incomplete panel or lamp set')
    if k in (first, second) and np.any(rows[25:29, 3] != 2048):
        raise ValueError('Missing pickup input')
    if np.any(rows[110:350, 2] != (lamp if phase else 0x7ffe)):
        raise ValueError('Wrong lamp in pocket')
    if phase == 2 and np.any(rows[110:350, 12] != 0x2fe3):
        raise ValueError('Wrong support in pocket')
    segment = rows[110:350]
    if np.any(segment[:, 11] != segment[0, 11]):
        raise ValueError('Layout changed during walk')
    path = segment[:, 9:11].copy().view('<f4')
    if not segment[0, 8] or np.any(segment[:, 8] != segment[0, 8]) or not np.array_equal(path[0], [x, start]):
        raise ValueError('Wrong villager or start')
    if not np.all(np.isfinite(path)) or np.linalg.norm(np.diff(path, axis=0), axis=1).max() > 4:
        raise ValueError('Discontinuous path')
    arrived = np.flatnonzero(np.linalg.norm(path-[x, goal], axis=1) < 4)
    stop = int(arrived[0]) if len(arrived) else len(path)-1
    path = path[:stop+1]
    for col in (39, 40, 43, 44):
        for z in (25, 27, 29, 31):
            if phase == 2 and col*32+16 == x and z == 29:
                continue
            if np.any(np.max(np.abs(path-[col*32+16, z*32+16]), axis=1) < 16):
                raise ValueError('Entered a panel cell')
    if not len(arrived):
        return None
    if segment[stop, 7] == 0:
        raise ValueError('No walk updates')
    deviation = np.abs(path[:, 0]-x).max()
    if phase == 2 and deviation > 2:
        raise ValueError('Detour through reopened lane')
    if phase < 2 and (deviation < 30 or not np.any(np.abs(path[:, 0]-(1328 if i%2 == 0 else 1360)) < 2)):
        raise ValueError('Missing detour into aisle')
    return stop, deviation


def requests(profiles, run):
    center = 976 if run == 1672 else 944
    for begin, end in ((0, 6), (6, 8)) if run == 1670 else ((0, 4), (4, 8)):
        matched = arrivals = stopped = 0
        lengths = []
        for i, folder in enumerate(profiles):
            data = np.asarray(read(folder/f'Pa{run}.bin', 3200), dtype='<u4')
            for k in range(begin, end):
                segment = data[k*400+110:k*400+350]
                x = ((1296, 1392) if run == 1670 else (1328, 1360))[i%2]
                dz = (32 if run == 1670 else 64)*(1 if k%2 else -1)
                pos = segment[:, 9:11].copy().view('<f4')
                counts = (32, 16, 16)
                if run == 1670 and k >= 4:
                    counts = (31, 16, 15) if k < 6 else (30, 15, 15)
                if (np.any(segment[:, 4:7] != counts) or not np.array_equal(pos[0], [x, center-dz])
                        or np.any(segment[:, 8] != segment[0, 8]) or not segment[0, 8]):
                    raise ValueError(f'R{run} {i} trial {k} setup')
                if run == 1672 and np.any(segment[:, 2] != (0x74 if i%2 else 0x7ffe)):
                    raise ValueError('Unexpected ground at row 27')
                if np.any(segment[:, 13]+segment[:, 14] != segment[:, 7]):
                    raise ValueError('Inconsistent walk counters')
                active = np.diff(segment[:, 13].astype(int)) > 0
                if not active.any():
                    continue
                matched += 1
                lengths.append(int(segment[-1, 13]))
                stopped += int(np.any(active & (np.diff(segment[:, 15].astype(int)) > 0)))
                near = np.linalg.norm(pos[1:]-[x, center+dz], axis=1) < 4
                arrivals += int(np.any(near & active))
        if stopped or not matched:
            raise ValueError(f'R{run} unexpected route stop or no matching goals')
        if (run == 1670 and begin == 6 and arrivals != 8) or (run == 1672 and begin == 4 and arrivals != 16):
            raise ValueError(f'R{run} missed clear route')
        print(f'R{run} {begin}–{end-1} matched {matched}, reached {arrivals}, '
              f'stopped {stopped}, updates {min(lengths)}–{max(lengths)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='Private trace folders 0 1 2 3')
    args = parser.parse_args()
    for run in (1666, 1667, 1668, 1669):
        first, second, count = (8, 16, 24) if run == 1667 else (4, 6, 8)
        phases = [[], [], []]
        incomplete = [0, 0, 0]
        for i, folder in enumerate(args.profiles):
            path = folder/f'Pa{run}.bin'
            rows = np.asarray(read(path, count*400), dtype='<u4')
            for k in range(count):
                phase = 0 if k < first else 1 if k < second else 2
                try:
                    result = check(rows[400*k:400*k+400], i, k, run)
                except ValueError as exc:
                    raise ValueError(f'{path} trial {k} {exc}') from exc
                if result is None:
                    incomplete[phase] += 1
                else:
                    phases[phase].append(result)
        for name, results, missing in zip(('lit', 'bare', 'open'), phases, incomplete):
            if results:
                times, offsets = zip(*results)
                print(f'R{run} {name} {len(results)} arrivals, {missing} incomplete, '
                      f'{min(times)}–{max(times)} updates, lateral {min(offsets):.2f}–{max(offsets):.2f}')
            else:
                print(f'R{run} {name} no arrivals, {missing} incomplete')
        if incomplete[2] or (run == 1668 and any(incomplete)):
            raise ValueError(f'R{run} missed expected destinations')
    for run in (1670, 1671, 1672):
        requests(args.profiles, run)


if __name__ == '__main__':
    main()
