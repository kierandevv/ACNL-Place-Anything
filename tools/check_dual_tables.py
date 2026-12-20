"""Compare dual table obstructions on the EUR WA private Azahar routes."""
import argparse
from pathlib import Path

from check_mixed_tables import mask, point, read_tables
from check_obstacle_recovery import phase


# Additional natural obstructions in the winter fixture. These traces
# stay separate from the comparison with just the two controlled visitors.
SNOW = {(4472, 'B'): 0, (4474, 'Z'): 38, (4504, 'A'): 31,
        (4522, 'V'): 18}


def measure(root, run, bits):
    label = ('UVYZ' if run % 4 else 'ABCD')[bits]
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    rows, links, _, seen = read_tables(root, run, bits, label, 760, secondary, pressure)
    outer, inner = (34, 26) if bits < 2 else (10, 18)
    end = 4620 if run in (4120, 4122, 4392, 4394, 4520, 4522) else 4200
    snow = SNOW.get((run, label))
    if snow is not None:
        first_live = next((r[3] for r in rows if mask(r, 10) & (1 << snow)), None)
        restored = 2764 if (run, label) == (4522, 'V') else None
        if first_live != restored or not any(r[61] == 257+snow for r in rows):
            raise ValueError(f'{label} additional snowball mismatch')
    if not links or max(r[63] for r in rows) != 2 + (snow is not None):
        raise ValueError(f'{label} missing links or two concurrent deferrals')
    for record, slot, clear in ((outer, 57, 4200), (inner, 13, end)):
        centre = (1392, 32*(21+2*(record//4))+16)
        blocked = 3 << record
        for t, r in enumerate(rows):
            if point(r, slot)[:2] != (centre if t < clear else (0, 0)):
                raise ValueError(f'{label} incorrect test position at {t}')
            if t < clear and mask(r, 10) & blocked:
                raise ValueError(f'{label} visitor overlap at {t}')
        reason = 513+record
        if (run, label, record) == (4408, 'A', 26):
            reason = 283  # An additional snowball pre-empted the visitor.
        if not any(r[61] == reason for r in rows[:clear]):
            raise ValueError(f'{label} missing refusal for {record}')
    if run in (4504, 4506, 4520, 4522) and any((r[56] & 255) == 53 and r[59] >= 96000 for r in rows[110:]):
        raise ValueError(f'{label} refused a request despite a free spare')
    if any(r[50] < 128*1024 or r[54] < 384*1024 or not r[59] for r in rows[110:]):
        raise ValueError(f'{label} heap reserve')
    blocked = (3 << outer) | (3 << inner)
    ready = [next((r[3] for r in rows[t:] if mask(r, 25) & (3 << k) == 3 << k), None)
             for k, t in ((outer, 4200), (inner, end))]
    others = {r[61] for r in rows if r[61]} - {513+outer, 513+inner}
    phases = [phase(rows[110:420], blocked), phase(rows[420:710], blocked),
              phase(rows[2520:4200], blocked)]
    if end > 4200:
        phases.append(phase(rows[4200:end], 3 << inner))
    phases.append(phase(rows[end:]))
    print(run, label, ready, sorted(others), seen, max(r[63] for r in rows), *phases)
    return ready, others, seen, phases


def audit(root, first, expected=None):
    # Keep failures in the reference data. Never discard a run just
    # because the two requests eventually succeeded.
    walks = []
    for run in (first, first+2):
        for bits in range(4):
            ready, others, seen, phases = measure(root, run, bits)
            label = ('UVYZ' if run % 4 else 'ABCD')[bits]
            snow = SNOW.get((run, label))
            if snow is not None:
                if others != {257+snow} or seen != (48 if snow == 18 else 47) or None in ready:
                    raise ValueError(f'R{run} unexpected third obstruction')
                continue
            if others or seen != 48 or None in ready:
                raise ValueError(f'R{run} incomplete or obstructed trial')
            walks.append(phases[2:])
    for i, group in enumerate(zip(*walks, strict=True)):
        totals = (min(p[0] for p in group), *(sum(p[k] for p in group) for k in (1, 2, 3)))
        print(first, len(walks), i, totals)
        if expected is not None and totals != expected[i]:
            raise ValueError(f'R{first} changed streaming measurements {totals}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    audit(args.root, 4104, [(20, 0, 134, 0), (16, 192, 159, 40)])
    for first in (4120, 4392):
        audit(args.root, first, [(20, 0, 134, 0), (17, 35, 87, 20), (15, 205, 102, 0)])

    audit(args.root, 4376, [(20, 0, 151, 7), (16, 207, 191, 40)])
    # The broader tie rule was rejected. Retain the adverse comparison.
    for run in (4408, 4410):
        for bits in range(4):
            ready, others, seen, phases = measure(args.root, run, bits)
            if run == 4408 and bits == 0:
                if others != {283} or ready[1] is not None:
                    raise ValueError('Expected persistent snowball on inner table')
            elif others or seen != 48 or None in ready:
                raise ValueError('Incomplete experimental route')
            elif bits == 3 and phases[-1] != (13, 25, 31, 22):
                raise ValueError('Changed D/Z clearance regression')

    audit(args.root, 4440, [(16, 60, 350, 110), (25, 6, 14, 0)])
    audit(args.root, 4472, [(17, 61, 177, 42), (16, 192, 173, 40)])
    audit(args.root, 4504, [(20, 6, 112, 0), (16, 112, 98, 16)])
    audit(args.root, 4520, [(21, 0, 121, 0), (17, 23, 57, 20), (18, 108, 54, 0)])
