"""Score one-step model opening forecasts on private single-pool turn traces."""
import csv
import sys
from pathlib import Path

from check_heap_map import free, read
from check_heap_ranges import difference, mask

RESERVE = 96000


def opening(state, span):
    """Estimate page-aligned bytes if one occupied span were returned."""
    start, stop = span
    for lo, hi in free(state):
        if lo == stop:
            stop = hi
        elif hi == start:
            start = lo
        elif lo < stop and hi > start:
            return 0
    return max(0, stop-start-16-(-(start+state[0]+16) % 4096))


def replay(rows, states):
    # The largest newly occupied range is an estimate. It can include work
    # from another actor. Use only history available by the retirement tick.
    spans = {}
    for t in range(1, min(4300, len(rows)-1)):
        new = mask(rows[t]) & ~mask(rows[t-1])
        if new.bit_count() > 1:
            raise ValueError("Concurrent admissions")
        if new:
            parts = difference(free(states[t-1]), free(states[t]))
            spans[new.bit_length()-1] = max(parts, key=lambda p: p[1]-p[0], default=None)
        change = rows[t][62]
        if t < 70 or not change >> 31 or change & 255 != 53:
            continue
        victim = (change >> 16 & 255)-1
        if mask(rows[t-1]) ^ mask(rows[t]) != 1 << victim:
            raise ValueError('Retirement mismatch')
        if not spans.get(victim):
            yield t, None
        else:
            yield t, opening(states[t], spans[victim]) >= RESERVE


def measure(root, run, index, lab):
    rows, states, _ = read(root, index, lab, run)
    for r in rows[70:]:
        if r[62] >> 31 and r[62] & (1 << 28) and (r[62] & 255 != 53 or run in (2510, 2522)):
            raise ValueError('Unexpected change of victim')
    attempts = missing = predicted = admissions = spare = failed = missed = 0
    for t, estimate in replay(rows, states):
        attempts += 1
        if run == 2510:
            if estimate is None:
                missing += 1
                continue
            selected = estimate
        else:
            selected = bool(rows[t][62] & (1 << 28))
        # The next sample can be after a new model consumed the opening.
        added = mask(rows[t+1]) & ~mask(rows[t])
        room = rows[t+1][61] >= RESERVE
        if selected:
            predicted += 1
            if added:
                admissions += 1
            elif room:
                spare += 1
            else:
                failed += 1
        elif run == 2510 and (added or room):
            missed += 1
    return [run, lab, attempts, missing if run == 2510 else '', predicted, admissions, spare,
            failed, missed if run == 2510 else '']


def straight(root, run, index, lab):
    from check_stream_order import compare
    values = compare(root, run, index, lab)
    if values[2:5] != [10, 32, 48] or values[8] or values[12]:
        raise ValueError('Unexpected route or actor coverage')
    return values + measure(root, run, index, lab)[4:8]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    if sys.argv[2:] == ['--straight']:
        from check_stream_reuse import FIELDS
        writer.writerow(FIELDS + ['missed', 'latest_settle', 'below16', 'longest_below16',
                                  'flagged', 'admitted', 'spare', 'failed'])
        for run in (2522, 2521, 2523, 2524):
            for index, lab in enumerate('ABCDUVYZ'):
                writer.writerow(straight(Path(sys.argv[1]), run, index, lab))
    else:
        writer.writerow(['run', 'profile', 'model_removals', 'missing', 'flagged', 'admitted',
                         'spare', 'failed', 'missed'])
        for run in (2510, 2517, 2518, 2519, 2520, 2525):
            for index, lab in enumerate('ABCDUVYZ'):
                writer.writerow(measure(Path(sys.argv[1]), run, index, lab))
