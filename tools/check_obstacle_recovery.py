"""Audit streamed tables and powered TVs while a native snowball occupies one tile."""
import argparse
from pathlib import Path

from check_mixed_tables import mask, point, read_tables, visibility
from check_mixed_registry import ROW


# These routes all use the same 48 positions. A lamp on a table is
# one tile south of its support. Count missing draws with one mask per row.
NEARBY = {
    z: sum(1 << k for k in range(48) if abs(z-21-2*(k//4)-(k%8 == 3)) <= 3)
    for z in range(18, 48)
}


def phase(rows, excluded=0):
    gaps = refusals = missing_tv = 0
    for r in rows:
        drawn = mask(r, 19)
        z = int(point(r, 5)[2]//32)
        gaps += (NEARBY.get(z, 0) & ~(drawn | excluded)).bit_count()
        refusals += (r[56] & 255) == 53
        missing_tv += not (drawn & mask(r, 25) & (1 << 21))
    return min(r[12].bit_count() for r in rows), gaps, refusals, missing_tv


def check(root, run, bits, ffmpeg, *, labels=None, budget=None, table=None, activation=None):
    if table is None:
        table = (run % 4 == 0 and run < 3200) or run in (3328, 3330, 3338)
    if labels is None:
        labels = 'ABCD' if run % 4 == 0 or run in (3210, 3254) else 'UVYZ'
    lab = labels[bits]
    target = (34 if bits < 2 else 10) if table else 20
    excluded = (3 if table else 1) << target
    pos = (1392, 1200 if bits < 2 else 816) if table else (1264, 1008)
    if activation is None:
        activation = {3152: (91, 95, 105, 93), 3154: (101, 97, 101, 97)}.get(run, (100,)*4)[bits]
    secondary, pressure = (240, 148) if table else (204, 180)
    if run == 3192:
        secondary, pressure = 376, 0
    elif run in (3194, 3198, 3200, 3206, 3222, 3226, 3230, 3238, 3242,
                 3246, 3250, 3254, 3262, 3266, 3270, 3346):
        secondary, pressure = 208, 176
    if budget is not None:
        secondary, pressure = budget
    rows, links, walk, seen = read_tables(root, run, bits, lab, 784, secondary, pressure,
                                          secondary_at=activation)
    historical = {(3152, 'B'): 3136, (3152, 'D'): 3136, (3154, 'V'): 3134}
    if (run, lab) in historical:
        previous = historical[run, lab]
        raw = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{previous}.bin'
        before = [r for r in ROW.iter_unpack(raw.read_bytes()) if r[3] < 4200]
        # The stage opening can vary with the TV programme. Compare the
        # two model openings, registration, matrices and admission decisions.
        def signature(r):
            return r[3], r[5:8], r[10:13], r[17:21], r[25:27], r[51:53], r[56]
        if list(map(signature, before)) != list(map(signature, rows[:4200])):
            raise ValueError(f'R{run} {lab} does not reproduce R{previous}')
    if run in (3188, 3190, 3240, 3242, 3268, 3270, 3324, 3326, 3344, 3346, 3682, 3746):
        if (walk != (31, 10, 0, 0, 0) or seen != 48 or not links
                or any(point(r, 57)[:2] != (1808, 1040) or r[61] or r[62] for r in rows)):
            raise ValueError(f'R{run} {lab} clear route changed')
        if ffmpeg and bits % 2 == 0:
            visibility(root, run, lab, ffmpeg)
        print(run, lab, 'clear', walk)
        return
    retries = 0
    for t, r in enumerate(rows):
        if point(r, 57)[:2] != (pos if t < 4200 else (1808, 1040)) or point(r, 59)[:2] != (1872, 1040):
            raise ValueError(f'R{run} {lab} obstacle moved at {t}')
        if t < 4200 and mask(r, 10) & excluded:
            raise ValueError(f'R{run} {lab} actor overlapped ball at {t}')
        if r[62] or r[61] not in (0, 257+target):
            raise ValueError(f'R{run} {lab} unexpected clearance failure at {t}')
        retries += bool(r[61])
    restored = next((r[3] for r in rows[4200:] if mask(r, 19) & mask(r, 25) & excluded == excluded), None)
    if seen != 48 or not links or not retries or restored is None:
        raise ValueError(f'R{run} {lab} missing release or attachment')
    phases = (phase(rows[110:420], excluded), phase(rows[2520:4200], excluded), phase(rows[4200:]))
    print(run, lab, retries, restored, *phases)
    return rows, retries, restored, phases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Check visible table and lamp at both marked turns on clear routes')
    args = parser.parse_args()
    summary = {0: [], 32: []}
    for first in (3152, 3154):
        for bits in range(4):
            reference = None
            trial = None
            for step in (0, 4, 8, 12, 20, 28, 32, 36):
                run = first+step
                result = check(args.root, run, bits, args.ffmpeg)
                if step == 36:
                    continue
                rows, retries, restored, phases = result
                if step in summary:
                    summary[step].append((retries, phases))
                positions = [r[5:8] for r in rows]
                if reference is None:
                    reference = positions
                elif positions != reference:
                    raise ValueError(f'R{run} changed the player route')
                if step and retries > 4:
                    raise ValueError(f'R{run} unnecessary retries')
                expected = (4363, 4204 if not step else 4205, 4204, 4389) if first == 3152 else (4202, 4280, 4202, 4280)
                if restored != expected[bits]:
                    raise ValueError(f'R{run} delayed restoration')
                if step == 20:
                    trial = result[1:]
                if step == 32 and (result[1:] != trial or any(p[3] for p in phases)):
                    raise ValueError(f'R{run} recovery or TV changed')

    for bits in range(4):
        reference = None
        for run in (3192, 3194, 3198, 3200, 3206, 3210):
            rows, retries, restored, phases = check(args.root, run, bits, args.ffmpeg)
            if run == 3198:
                reference = phases
            if run == 3206 and phases != reference:
                raise ValueError('208 KiB fallback changed from the queue-only control')
            if run == 3210 and phases != summary[32][4+bits][1]:
                raise ValueError('204 KiB fallback no longer matches the guarded trial')

    for step, samples in summary.items():
        totals = [sum(n for n, _ in samples)]
        for phase_id in (1, 2):
            counts, gaps, refusals, tv = zip(*(phases[phase_id] for _, phases in samples))
            totals.extend((min(counts), sum(gaps), sum(refusals), sum(tv)))
        expected = ([792, 20, 0, 300, 24, 10, 379, 284, 486] if not step else
                    [24, 18, 18, 89, 0, 21, 3, 37, 0])
        if totals != expected:
            raise ValueError(f'R{3152+step} pair changed {totals}')
        print(3152+step, totals)


if __name__ == '__main__':
    main()
