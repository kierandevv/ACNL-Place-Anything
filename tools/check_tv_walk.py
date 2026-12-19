"""Compare the optional 32-slot loader with a trailing camera in private TV towns."""
from collections import Counter
from pathlib import Path
import sys

from check_cluster_walk import check_recovery, distance
from check_continue_walk import cold, ROW as SAVE_ROW
from check_slot_wait import ROW, TURN, bits, inspect
from check_snow_route import path
from check_tv_stage import late


def coverage(rows, records, window):
    counts = Counter()
    for t in window:
        row = rows[t]
        previous = rows[t-1]
        live = row[3] | row[4] << 32
        old = previous[3] | previous[4] << 32
        if row[5] & ~row[3] or row[6] & ~row[4] or live.bit_count() != row[7].bit_count():
            raise ValueError('Invalid actor set')
        counts['removed'] += (old & ~live).bit_count()
        counts['refused'] += (row[10] & 255) == 53
        missing = ((1 << 48)-1) & ~(row[5] | row[6] << 32)
        for k in bits(missing):
            d = distance(records[k], int(row[1]//32), int(row[2]//32))
            if d <= 5:
                counts[d] += 1
    return tuple(counts[k] for k in (0, 1, 2, 3, 4, 5, 'removed', 'refused'))


def compare(root, control, trial, lab, window):
    records = check_recovery(root, trial, lab)
    if records != check_recovery(root, control, lab):
        raise ValueError('Layout changed')
    samples = []
    for run in (control, trial):
        rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
        if len(rows) != 4200 or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Incomplete walk or memory error')
        samples.append(rows)
    a, b = samples
    if (trial, lab) == (2662, 'B'):
        # Reversal outlier starts after the twelve measured turns.
        changed = [i for i, (x, y) in enumerate(zip(a, b)) if x[1:3] != y[1:3]]
        peak = max(abs(x[j]-y[j]) for x, y in zip(a, b) for j in (1, 2))
        if (changed != list(range(3561, 4200)) or peak != 1.1650390625 or
                any(x[0] != y[0] or x[3:8] != y[3:8] or x[14:] != y[14:]
                    for x, y in zip(a[3540:], b[3540:]))):
            raise ValueError('Unexpected rapid reversal trace')
        print('R2662 B rapid path differs, peak', peak)
    elif any(x[:3] != y[:3] for x, y in zip(a, b)):
        raise ValueError('Walk positions or inputs changed')
    old, new = [coverage(rows, records, window) for rows in samples]
    if any(y > x for x, y in zip(old, new)):
        raise ValueError(f'Regression on {trial} {lab} {old} {new}')
    print(trial, lab, old, new)
    return records, a, b


def turns(root, trial, town, size):
    records, control, test = compare(root, trial-1, trial, town, TURN)
    for rows in control, test:
        allocated = False
        for t, row in enumerate(rows):
            flags = row[13]
            if flags & 0x80060000 or bool(flags & 65536) != (t >= 3):
                raise ValueError('Pressure, power or attachment mismatch')
            if flags & (1 << 20):
                if flags >> 22 != size or row[12] < 128*1024:
                    raise ValueError('Pool size or opening')
                allocated = True
            elif allocated:
                raise ValueError('Lost pool')
        cleaned = [r[:13]+(r[13] & 65535,)+r[14:] for r in rows]
        _, metrics, missed = inspect(cleaned, 'ABCDUVYZ'.index(town), records, Counter())
        if (not allocated or missed or metrics[2] != 12 or
                any(r[14] & 4095 != 4095 for r in rows[1440:3540:190])):
            raise ValueError('Turn endpoint')
        if coverage(rows, records, range(4150, 4200))[-2:] != (0, 0):
            raise ValueError('Removals or model rejections at rest')
    rapid = range(3540, 4100)
    if coverage(control, records, rapid) != coverage(test, records, rapid):
        raise ValueError('Rapid reversal changed')


def check(root):
    for index, town in enumerate('ABCDUVYZ'):
        old, new = [cold(root, index, town, save=2634, restart=v) for v in (2655, 2663)]
        if new[3:5] != old[3:5] or new[-1] > old[-1]:
            raise ValueError('Cold walk regression')
        positions = []
        for run in (2655, 2663):
            rows = SAVE_ROW.iter_unpack(path(root, run, town, 'Pa').read_bytes())
            positions.append([(r[5], r[7]) for r in rows if r[3] < 1260])
        if positions[0] != positions[1]:
            raise ValueError('Cold path changed')
        print(2663, town, old[-1], new[-1])
    turns(root, 2666, 'B', 204)
    for town in 'VY':
        for run, base, size in ((2656, 2654, 204), (2657, 2651, 208)):
            late(root, run, town, size)
            records, _, walk = compare(root, base, run, town, range(70, 4200))
            # The test driver jumps to the television at 620.
            for window in (range(70, 620), range(780, 4200)):
                if any(coverage(walk, records, window)[:3]):
                    raise ValueError('Unexpected close gap')
    for town in 'BCVY':
        _, control, test = compare(root, 2653, 2658, town, range(70, 4200))
        for a, b in zip(control[390::420], test[390::420]):
            if a[14:] != b[14:]:
                raise ValueError('Straight stop changed')
        turns(root, 2660, town, 208)
        turns(root, 2662, town, 204)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
