"""Verify late stage allocations during the EUR WA Hardware32 route."""
from pathlib import Path
import sys

from check_cluster_walk import check_recovery
from check_slot_wait import ROW, close_windows, percentile
from check_snow_route import path

PROFILES = 'ABCDUVYZ'
MINIMUM = 96 * 1024


def check_blocked(rows, start, stop, retain):
    original = rows[start-1][3:5]
    blocked = 0
    for row in rows[start:stop]:
        event = row[10]
        if not 0 < row[12] < MINIMUM or not row[13] & (1 << 15):
            raise ValueError('Missing late allocation')
        if event >> 31 or (event >> 30 and event & 255 not in (8, 51)):
            raise ValueError('Replacement attempted below stage minimum')
        if retain and row[3:5] != original:
            raise ValueError('Changed retained records')
        blocked += (event & 255) == 51
    if not blocked or rows[stop][12] < MINIMUM or rows[stop][13] & (1 << 15):
        raise ValueError('Missing refusal or release')
    for t in range(stop, stop+60):
        event = rows[t][10]
        if event >> 30 and not event & 255:
            k = event >> 8 & 255
            if not (rows[t+1][5] | rows[t+1][6] << 32) >> k & 1:
                raise ValueError('Missing matrix after recovery')
            return t-stop
    raise ValueError('Restoration did not resume')


def verify(root, run, lab):
    records = check_recovery(root, run, lab)
    rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
    if len(rows) != 4200 or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
        raise ValueError('Incomplete trace or memory error')
    first = next(t for t, r in enumerate(rows) if r[13] & (1 << 20))
    if not 3 < first < 400 or rows[first-1][12] != 363680 or rows[first][12] < 128*1024:
        raise ValueError('Unexpected initial stage opening')
    for t, row in enumerate(rows):
        flags = row[13]
        if (row[0] & 0x0fffffff != PROFILES.index(lab) << 16 | t or flags & 0x80060000
                or bool(flags & (1 << 16)) != (t >= 3)
                or flags >> 22 != (216 if t >= first else 0)
                or bool(flags & (1 << 20)) != (t >= first)):
            raise ValueError(f'Actor, pool or identity mismatch {lab} {t}')
        live = row[3] | row[4] << 32
        drawn = row[5] | row[6] << 32
        ready = row[14] | row[15] << 32
        if live >> 48 or live.bit_count() != row[7].bit_count() or drawn & ~live or ready & ~drawn:
            raise ValueError('Invalid actor masks')
    start, stop = (400, 810) if run == 2611 else (2400, 3160)
    sample = rows[start:stop]
    low = min(r[7].bit_count() for r in sample)
    free = min(r[12] for r in sample)
    removed = sum(r[10] >> 31 for r in sample)
    gaps = sum(b-a for _, a, b in close_windows(rows, records, range(start, stop)))
    delay = None
    if run in (2607, 2608):
        if free < MINIMUM or any(r[10] & 255 == 51 for r in sample):
            raise ValueError('Unexpected low memory control')
    elif run == 2609:
        if (low != 2 or removed != 38 or free != 89248
                or sum(r[10] >> 31 and r[10] & 255 == 51 for r in sample) != 37):
            raise ValueError('Did not reproduce cascade')
    else:
        delay = check_blocked(rows, start, stop, run == 2610)
    for t in (3340, 3530):
        if rows[t][7].bit_count() != 32 or rows[t][14] & 4095 != 4095:
            raise ValueError('Missing actors after stage release')
    print(run, lab, free, low, removed, gaps, delay)


def timing(root, lab):
    for run in (2612, 2613):
        check_recovery(root, run, lab)
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Timing run memory error')
    control = path(root, 2579, lab, 'Pa').read_bytes()
    if path(root, 2612, lab, 'Pa').read_bytes() != control:
        raise ValueError('Single-pool control drift')
    ticks = []
    timed = path(root, 2613, lab, 'Pa').read_bytes()
    for ref, sample in zip(ROW.iter_unpack(control), ROW.iter_unpack(timed), strict=True):
        if ref[:12] != sample[:12] or ref[13:] != sample[13:]:
            raise ValueError('Timing probe changed route')
        event = sample[10]
        if bool(sample[12]) != bool(event >> 30 and event & 255 == 8 and event >> 16 & 255):
            raise ValueError('Unexpected stage query')
        if sample[12]:
            ticks.append(sample[12])
    return ticks


if __name__ == '__main__':
    for run in range(2607, 2612):
        for lab in ('AV' if run == 2609 else PROFILES):
            verify(Path(sys.argv[1]), run, lab)
    ticks = [t for lab in PROFILES for t in timing(Path(sys.argv[1]), lab)]
    print('Stage checks, median, p95, max ms', len(ticks),
          *(percentile(ticks, p)/268123.48 for p in (50, 95, 100)))
