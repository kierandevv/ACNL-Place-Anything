"""Replay observed model releases on the two-table EUR WA stress case."""
from itertools import combinations
from pathlib import Path
import struct
import sys

from check_cluster_walk import PREFIX, check_recovery, layout_files
from check_layout import supports
from check_heap_forecast import RESERVE
from check_heap_ranges import difference
from check_slot_wait import ROW
from check_snow_route import path

SNAPSHOT = struct.Struct('<172I')
SUPPORTS = {1: {6, 7}, 3: {10, 11}}


def capacity(ranges):
    """Coalesce touching free spans before header and page alignment."""
    best = 0
    end = None
    for lo, hi in sorted(ranges):
        if lo >= hi or (end is not None and lo < end):
            raise ValueError('Invalid free ranges')
        if lo != end:
            start = (lo + 16 + 4095) & ~4095
        end = hi
        best = max(best, end - start)
    return best


def replay(initial, released):
    for count in range(len(released)+1):
        for subset in combinations(released, count):
            if any(k in subset and not children.issubset(subset)
                   for k, children in SUPPORTS.items()):
                continue
            spans = [span for k in subset for span in released[k]]
            yield subset, capacity(initial + spans)


def holes(record):
    count = record[5]
    if not 1 <= count <= 32:
        raise ValueError('Missing heap snapshot')
    spans = list(zip(record[6:6+2*count:2], record[7:7+2*count:2]))
    if capacity(spans) != record[4]:
        raise ValueError('Native and reconstructed openings differ')
    return spans


def verify(root):
    control = path(root, 2589, 'D', 'Pa').read_bytes()
    rows = list(ROW.iter_unpack(control))
    for run in (2592, 2593):
        check_recovery(root, run, 'D')
        if (path(root, run, 'D', 'Pa').read_bytes() != control or
                b'unmapped' in (root/f'wall{run}D.log').read_bytes().lower()):
            raise ValueError('Route mismatch or memory error')
        trace = list(SNAPSHOT.iter_unpack(path(root, run, 'D', 'Heap').read_bytes()))
        if len(trace) != 18:
            raise ValueError('Incomplete capture')
        if run == 2592:
            reference = trace[4:16]
        elif trace[4:16] != reference:
            raise ValueError('Different retirement sequence')
    links = supports(layout_files(root/'open2269D')[f'{PREFIX}-0.bin'])
    for table, children in SUPPORTS.items():
        if {child for child, base in links.items() if base == table} != children:
            raise ValueError('Unexpected table dependencies')
    released = {}
    for i, k in enumerate((11, 7, 6, 1, 10, 3)):
        t = 3047+i
        before, immediate, later = trace[4+2*i:7+2*i]
        event = rows[t][10]
        if (before[:2] != (t, event) or immediate[:2] != (t, event) or later[0] != t+1
                or not event >> 31 or event & 65535 != (17 << 8) | 53
                or (event >> 16 & 255) != k+1 or rows[t-1][3] ^ rows[t][3] != 1 << k
                or rows[t][11] != before[4] or holes(before) != holes(immediate)):
            raise ValueError(f'Unexpected retirement at {t}')
        old, new = holes(before), holes(later)
        if list(difference(old, new)):
            raise ValueError('Intervening allocation')
        released[k] = list(difference(new, old))
        if not released[k]:
            raise ValueError('Missing release')
        print(t, k, sum(hi-lo for lo, hi in released[k]), before[4], later[4])
    main = {k: max(spans, key=lambda pair: pair[1]-pair[0]) for k, spans in released.items()}
    if any(main[left][1] != main[right][0] for left, right in ((1, 3), (3, 6), (6, 7))):
        raise ValueError('Unexpected model boundaries')
    if rows[3053][10] & 65535 != 17 << 8 or not rows[3053][3] & (1 << 17):
        raise ValueError('Missing cushion')
    results = list(replay(holes(trace[4]), released))
    best = [max(size for subset, size in results if len(subset) == n) for n in range(7)]
    if len(results) != 25 or max(best[:-1]) >= RESERVE or best[-1] != 155432:
        raise ValueError('Unexpected subset replay')
    print('Largest aligned opening by removal count', best)


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
