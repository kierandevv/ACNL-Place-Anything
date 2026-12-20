"""Check native model heap openings and TV/table restores under forced memory pressure."""
import argparse
from pathlib import Path

from check_mixed_tables import mask, point, read_tables


BUDGETS = {
    2956: (760, 208, 176), 2958: (760, 204, 180),
    2960: (744, 240, 148), 2962: (736, 0, 148),
    2972: (760, 208, 176), 2974: (760, 204, 180),
    2976: (792, 208, 176), 2978: (792, 204, 180),
    2980: (736, 240, 148), 2982: (736, 240, 148),
    2988: (740, 240, 148), 2990: (740, 240, 148),
    3000: (736, 240, 148), 3002: (740, 240, 148),
    3008: (736, 240, 148), 3010: (740, 240, 148),
    3012: (792, 208, 176), 3014: (792, 204, 180),
    3016: (736, 240, 148), 3018: (740, 240, 148),
    3020: (792, 208, 148), 3022: (792, 376, 0),
    3026: (740, 240, 148),
}
OBSTRUCTIONS = {(2956, 'A'): 47, (2976, 'D'): 13, (2980, 'D'): 41}


def phase(rows):
    gaps = 0
    for r in rows:
        z = int(point(r, 5)[2]//32)
        drawn = mask(r, 19)
        for k in range(48):
            if abs(z-21-2*(k//4)-(k%8 == 3)) <= 3 and not drawn & (1 << k):
                gaps += 1
    return min(r[12].bit_count() for r in rows), sum((r[56] & 255) == 53 for r in rows), gaps


def check(root, run, bits):
    lab = ('UVYZ' if run % 4 and run != 3022 else 'ABCD')[bits]
    primary, secondary, pressure = BUDGETS[run]
    rows, links, walk, seen = read_tables(root, run, bits, lab, primary, secondary, pressure,
                                           secondary_at=105 if (run, lab) == (2980, 'D') else 100)
    sample = rows[110]
    before, after = sample[44], sample[54]
    if (before < (primary+388)*1024 or after < 384*1024
            or before-after != primary*1024 or not links
            or any(r[44] != before or r[54] != after for r in rows[110:])):
        raise ValueError(f'R{run} {lab} structure reserve or missing attachment')
    opening = min(r[50] for r in rows[110:])
    if opening < 96*1024:
        raise ValueError(f'R{run} {lab} stage below admission floor')
    start = phase(rows[110:420])
    jump = phase(rows[420:710])
    print(run, lab, before, after, opening, start, jump, walk, seen)

    blocked = OBSTRUCTIONS.get((run, lab))
    if blocked is not None:
        if seen != 47 or any(mask(r, 10) & (1 << blocked) for r in rows[2520:]):
            raise ValueError(f'R{run} {lab} expected obstruction at {blocked}')
    elif seen != 48:
        raise ValueError(f'R{run} {lab} incomplete coverage')
    if run >= 3012 and primary == 792 and (start != (31, 0, 0) or jump != (31, 0, 0)):
        raise ValueError(f'R{run} {lab} approach or jump regression')
    return walk


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    for run in BUDGETS:
        metrics = list(zip(*(check(args.root, run, bits) for bits in range(4))))
        total = (min(metrics[0]), *(sum(v) for v in metrics[1:]))
        print('Walk', run, total)
        expected = {
            2958: (13, 26, 160, 106, 432),
            2962: (9, 0, 6162, 3608, 1566),
            3016: (10, 34, 392, 42, 230),
            3018: (19, 38, 2, 20, 58),
        }.get(run, (31, 40, 0, 0, 0) if run >= 3012 else None)
        if expected and total != expected:
            raise ValueError(f'R{run} expected {expected}, got {total}')


if __name__ == '__main__':
    main()
