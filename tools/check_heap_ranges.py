"""Measure released heap ranges and first recoveries on the Azahar turn route."""
import csv
from itertools import groupby
from pathlib import Path
import sys

from check_heap_map import free, read
from check_walk_turns import KEY, PREFIX, decode, layout_files


def difference(a, b):
    """Return half-open ranges present in a and absent in b."""
    for start, stop in a:
        for left, right in b:
            if left >= stop:
                break
            if right <= start:
                continue
            if start < left:
                yield start, left
            start = max(start, right)
            if start >= stop:
                break
        if start < stop:
            yield start, stop


def mask(r):
    return r[6] | r[8] << 32


def releases(rows, states):
    for t in range(70, min(len(rows), 4300)-1):
        if (rows[t][62] >> 31) == 0:
            continue
        if mask(rows[t+1]) & ~mask(rows[t]):
            continue
        before, after = states[t:t+2]
        old, new = free(before), free(after)
        if list(difference(old, new)):
            raise ValueError(f'Unexpected allocation at {t+1}')
        parts = list(difference(new, old))
        if not parts or before[2] <= after[2]:
            raise ValueError(f'Missing release at {t+1}')
        victim = (rows[t][62] >> 16 & 255)-1
        if mask(rows[t-1]) ^ mask(rows[t]) != 1 << victim:
            raise ValueError('Unexpected actor change')
        yield t, victim, len(parts), sum(b-a for a, b in parts), before[2]-after[2]


def dips(rows, states, pieces):
    """First recovery of a 96,000-byte opening in each sub-12 turn interval."""
    for low, times in groupby(range(1260, 3540), lambda t: rows[t][9].bit_count() < 12):
        if not low:
            continue
        ticks = list(times)
        first, last = ticks[0], ticks[-1]
        nadir = min(ticks, key=lambda t: rows[t][9].bit_count())
        recovery = next((t for t in range(nadir, last+2) if rows[t][61] >= 96000), None)
        item = None
        segments = None
        if recovery and recovery > nadir:
            change = mask(rows[recovery-2]) & ~mask(rows[recovery-1])
            if change.bit_count() == 1:
                index = change.bit_length()-1
                item = pieces[index][0]
                segments = len(list(difference(free(states[recovery]), free(states[recovery-1]))))
        yield first, last, nadir, rows[nadir][9].bit_count(), recovery, item, segments


def measure(root, run, index, lab):
    rows, states, _ = read(root, index, lab, run)
    pieces = decode(layout_files(root/f'open2269{lab}')[f'{PREFIX}-0.bin'], KEY, 0)[1]
    isolated = list(releases(rows, states))
    cushions = [(parts, size) for _, k, parts, size, _ in isolated if pieces[k][0] == 0x2d42]
    events = list(dips(rows, states, pieces))
    return [run, lab, len(isolated), sum(parts > 1 for _, _, parts, _, _ in isolated),
            len(cushions), sum(parts > 1 for parts, _ in cushions),
            min((size for _, size in cushions), default=''), max((size for _, size in cushions), default=''),
            len(events), sum((event[-1] or 0) > 1 for event in events),
            sum(event[-2] == 0x2d42 for event in events),
            sum(event[-2] is None for event in events)]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'isolated', 'split', 'cushions', 'split_cushions',
                     'min_cushion_bytes', 'max_cushion_bytes', 'dips', 'split_at_recovery',
                     'cushion_at_recovery', 'unattributed'])
    for run in (2510, 2512, 2513, 2514, 2515, 2516):
        for i, lab in enumerate('ABCDUVYZ'):
            writer.writerow(measure(Path(sys.argv[1]), run, i, lab))
