"""Compare dual table obstructions on the EUR WA private Azahar routes."""
import argparse
from pathlib import Path

from check_mixed_tables import mask, point, read_tables
from check_obstacle_recovery import phase


def measure(root, run, bits):
    label = ('UVYZ' if run % 4 else 'ABCD')[bits]
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    rows, links, _, seen = read_tables(root, run, bits, label, 760, secondary, pressure)
    outer, inner = (34, 26) if bits < 2 else (10, 18)
    end = 4620 if run >= 4120 else 4200
    if not links or max(r[63] for r in rows) != 2:
        raise ValueError(f'{label} missing links or two concurrent deferrals')
    for record, slot, clear in ((outer, 57, 4200), (inner, 13, end)):
        centre = (1392, 32*(21+2*(record//4))+16)
        blocked = 3 << record
        for t, r in enumerate(rows):
            if point(r, slot)[:2] != (centre if t < clear else (0, 0)):
                raise ValueError(f'{label} incorrect test position at {t}')
            if t < clear and mask(r, 10) & blocked:
                raise ValueError(f'{label} visitor overlap at {t}')
        if not any(r[61] == 513+record for r in rows[:clear]):
            raise ValueError(f'{label} missing refusal for {record}')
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


def audit(root, first, expected):
    # Keep failures in the reference data. Never discard a run just
    # because the two requests eventually succeeded.
    walks = []
    for run in (first, first+2):
        for bits in range(4):
            ready, others, seen, phases = measure(root, run, bits)
            if others or seen != 48 or None in ready:
                raise ValueError(f'R{run} incomplete or obstructed trial')
            walks.append(phases[2:])
    for group, reference in zip(zip(*walks), expected, strict=True):
        totals = (min(p[0] for p in group), *(sum(p[k] for p in group) for k in (1, 2, 3)))
        if totals != reference:
            raise ValueError(f'R{first} changed streaming measurements {totals}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    audit(args.root, 4104, [(20, 0, 134, 0), (16, 192, 159, 40)])
    audit(args.root, 4120, [(20, 0, 134, 0), (17, 35, 87, 20), (15, 205, 102, 0)])
