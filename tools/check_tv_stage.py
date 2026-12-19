"""Check the private EUR WA straight walk at a native TV programme change."""
from pathlib import Path
from struct import Struct
import sys

from check_cluster_walk import check_recovery
from check_continue_walk import cold
from check_slot_wait import ROW, close_windows
from check_snow_route import path

SNAPSHOT = Struct('<128I')
NEXT_TV = 0x343600
FURNITURE = 0x690568


def holes(s):
    base = s[2]
    if (s[3] != 0x905a88 or s[4] != base or not s[6] & 1 or
            not 0 < s[7] <= 16 or not s[8]):
        raise ValueError('Missing locked stage sample')
    end = base + 152
    result = {}
    for i in range(12, 12+2*s[7], 2):
        start = base + s[i]
        if start < end or not s[i+1] or start & 3:
            raise ValueError('Invalid free list')
        end = start + 16 + s[i+1]
        if end > base + s[5]:
            raise ValueError('Free block beyond stage')
        result[start] = end
    if max(end - ((start+16+4095) & ~4095) for start, end in result.items()) != s[1]:
        raise ValueError('Aligned opening mismatch')
    return result


def relocation(before, after):
    old, new = holes(before), holes(after)
    start = after[2]+after[48]
    size = after[49]
    if (after[2] != before[2] or before[8] != after[8] or size != 20480
            or after[51] != 0x905a88 or after[122] != NEXT_TV
            or after[125] != size or after[126] != after[2]
            or before[1]-after[1] != size or start not in old):
        raise ValueError('Unexpected allocation')
    end = old.pop(start)
    old[start+16+size] = end
    if (not old.items() <= new.items() or len(new) != len(old)+1
            or sum(new.values())-sum(new) != sum(old.values())-sum(old)+size+16):
        raise ValueError('Expected replacement and release of one TV block')


def check(root, run, lab, kib):
    records = check_recovery(root, run, lab)
    rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
    snapshots = [s for s in SNAPSHOT.iter_unpack(path(root, run, lab, 'Stage').read_bytes()) if s[2]]
    if len(rows) != 4200 or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
        raise ValueError('Incomplete route or memory error')
    changes = [i for i, r in enumerate(rows) if not i or r[12] != rows[i-1][12]]
    if len(changes) not in (3, 4) or changes[:2] != [0, 3]:
        raise ValueError('Unexpected opening changes')
    if [s[0] for s in snapshots] != [0, 3, 6] + [t+d for t in changes[2:] for d in (0, 3)]:
        raise ValueError('Incomplete stage trace')
    for s in snapshots:
        holes(s)
        if rows[s[0]][12] != s[1]:
            raise ValueError('Stage opening changed during sample')
    if (snapshots[1][49] != 176*1024 or snapshots[3][49] != kib*1024
            or snapshots[3][122] != FURNITURE):
        raise ValueError('Unexpected pressure fixture or model heap')
    if len(changes) == 4:
        relocation(snapshots[4], snapshots[5])
    for t, r in enumerate(rows):
        flags = r[13]
        if (flags & 0x80060000 or bool(flags & 65536) != (t >= 3)
                or flags >> 22 != (kib if t >= changes[2] else 0)
                or bool(flags & (1 << 20)) != (t >= changes[2])):
            raise ValueError('Fixture, link, power or fallback mismatch')
    misses = []
    for i, r in enumerate(rows[390::420]):
        east = ('ABCDUVYZ'.index(lab)+i) % 2 == 0
        expected = 0xf0f0e739cfff if east else 0x0f0f18c63335
        if (r[14] | r[15] << 32) != expected:
            misses.append(i)
    gaps = sum(end-start for _, start, end in close_windows(rows, records, range(70,4200)))
    reserve = min(r[12] for r in rows[3:])
    refusals = sum(r[10] & 255 == 53 for r in rows)
    expected = {(2644, 'D'): 73, (2644, 'U'): 23, (2644, 'Y'): 23, (2645, 'D'): 28}
    if refusals != expected.get((run, lab), 0):
        raise ValueError('Unexpected model refusals')
    if misses != ([0, 2, 4, 6, 8] if (run, lab) in ((2643, 'A'), (2645, 'D')) else []):
        raise ValueError('Unexpected endpoint mismatch')
    if (len(changes) == 4) != (lab == 'B'):
        raise ValueError('Missing or unexpected TV relocation')
    if run in (2646, 2653):
        if reserve < 128*1024:
            raise ValueError('Stage reserve lost')
        control = ROW.iter_unpack(path(root, 2642, lab, 'Pa').read_bytes())
        for a, b in zip(control, rows, strict=True):
            if a[:11]+a[14:] != b[:11]+b[14:]:
                raise ValueError('Route, admission or readiness changed')
    print(run, lab, changes[3:], reserve, misses, refusals, gaps)


def late(root, run, lab, kib):
    records = check_recovery(root, run, lab)
    rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
    tv = 10 if lab == 'V' else 11
    if (len(rows) != 4200 or records[tv][0] != 0x2f28 or records[tv][4] != 1
            or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower()):
        raise ValueError('Incomplete late TV trial')
    for t, row in enumerate(rows):
        on = 785 <= t < 2315
        flags = row[13]
        if (flags & 0x80060000 or bool(flags & 65536) != (t >= 3)
                or flags >> 22 != (kib if t >= (135 if lab == 'V' else 134) else 0)):
            raise ValueError('Stage, actor, power or support mismatch')
        if row[11] >> 16 != (0x201 if on else 0x100):
            raise ValueError('Unexpected TV state')
        if 780 <= t < 2490:
            if (not row[14] & (1 << tv) or row[7].bit_count() != 32
                    or row[1:3] != (1360 if lab == 'V' else 1392, 1007)):
                raise ValueError('Unexpected TV approach or readiness')
        if t in (390, 2910, 3330, 3750, 4170):
            east = (t//420 % 2 == 0) == (lab == 'Y')
            if row[14] | row[15] << 32 != (0xf0f0e739cfff if east else 0x0f0f18c63335):
                raise ValueError('Missed stop on TV walk')
    samples = [s for s in SNAPSHOT.iter_unpack(path(root, run, lab, 'Stage').read_bytes()) if s[2]]
    if samples[1][49] != (180 if run in (2652, 2654, 2656) else 176)*1024 or samples[3][49] != kib*1024:
        raise ValueError('Unexpected stage pressure')
    changes = [i for i, r in enumerate(rows) if not i or r[12] != rows[i-1][12]]
    if [s[0] for s in samples] != [0, 3, 6] + [t+d for t in changes[2:] for d in (0, 3)]:
        raise ValueError('Incomplete late TV snapshots')
    for sample in samples:
        holes(sample)
        if rows[sample[0]][12] != sample[1]:
            raise ValueError('Stage sample mismatch')
    if len(samples) == 7:
        relocation(samples[4], samples[5])
        if not 785 <= samples[5][0] < 2315:
            raise ValueError('Expected change during playback')
    elif len(samples) != 5 or (run, lab) != (2649, 'Y'):
        raise ValueError('Unexpected stage events')
    floor = min(r[12] for r in rows[3:])
    refusals = sum(r[10] & 255 == 53 for r in rows)
    gaps = sum(end-start for _, start, end in close_windows(rows, records, range(70, 4200)))
    expected = {(2648, 'Y'): 2, (2650, 'Y'): 3, (2652, 'Y'): 3}
    if refusals != expected.get((run, lab), 0) or (run >= 2651 and floor < 128*1024):
        raise ValueError('Late TV regression')
    print(run, lab, kib, floor, refusals, gaps)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for trial, size in ((2642, 216), (2643, 216), (2644, 204), (2645, 208), (2646, 216)):
        for town in 'ABCDUVYZ':
            check(root, trial, town, 204 if trial == 2646 and town in 'BC' else size)
    for trial in (2647, 2655):
        for index, town in enumerate('ABCDUVYZ'):
            result = cold(root, index, town, save=2634, restart=trial)
            if town == 'B' and result[5] != 134304:
                raise ValueError('Expected cold TV pressure')
            print(*result)
    for trial, size in ((2648, 216), (2649, 208), (2650, 204), (2651, 208), (2652, 204), (2654, 204)):
        for town in 'VY':
            late(root, trial, town, size)
    for town in 'ABCDUVYZ':
        check(root, 2653, town, 208 if town in 'BCVY' else 216)
