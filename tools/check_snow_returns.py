"""Check isolated snowball footprint replays on private EUR WA Azahar saves."""
import argparse
from pathlib import Path

from check_dual_tables import (mask, near_gaps, point, read_tables, tv_losses,
                               verify_bank_route, verify_openings)


def replay(root, run, label):
    bits = 'UV'.index(label)
    rows, links, _, seen = read_tables(root, run, bits, label, 764, 204, 180)
    folder = root/f'azdense{label}/user/sdmc/Vapecord'
    verify_bank_route(rows)
    verify_openings(folder/f'Hp{run}.bin', rows, {})
    if not links or seen != 48 or max(r[63] for r in rows) != 3:
        raise ValueError(f'R{run} {label} coverage')
    if any(r[44] != 1181148 or r[54] != 398812 or r[50] < 128*1024 or not r[59]
           for r in rows[110:]):
        raise ValueError(f'R{run} {label} changed reserves')
    # Positions are sampled before the game's next update. The footprint
    # remains unavailable while the injected point is present.
    record, position, release, blocked = ((10, 1360 | (816 << 16), 4261, 3 << 10),
                                          (17, 1296 | (944 << 16), 3876, 1 << 17))[bits]
    codes = set()
    for tick, r in enumerate(rows):
        if r[16] or r[55] != (position if tick < release else 0):
            raise ValueError(f'R{run} {label} replay input at {tick}')
        if tick < release and mask(r, 10) & blocked:
            raise ValueError(f'R{run} {label} early restore at {tick}')
        for k, slot, z in ((34, 57, 1200), (26, 13, 1072)):
            if (point(r, slot)[:2] != ((1392, z) if tick < 4200 else (0, 0))
                    or tick < 4200 and mask(r, 10) & (3 << k)):
                raise ValueError(f'R{run} {label} visitor overlap at {tick}')
        if r[61]:
            codes.add(r[61])
    if codes != {547, 539, 257+record}:
        raise ValueError(f'R{run} {label} unexpected obstruction codes {codes}')
    first = next(r[3] for r in rows if mask(r, 10) & (1 << record))
    gaps = near_gaps(rows[2520:], 34, 26, 4200)
    # Exclude only the deliberately blocked records while the point is active.
    free_gaps = sum(t >= release or not blocked & (1 << k)
                    for k, ticks in gaps.items() for t in ticks)
    minimum = min(r[12].bit_count() for r in rows[4200:])
    refusals = sum((r[56] & 255) == 53 for r in rows[4200:])
    if rows[6690][12].bit_count() != 32:
        raise ValueError(f'R{run} {label} final stop')
    return rows, (first, free_gaps, tv_losses(rows), minimum, refusals)


# Original ordering, then southbound plain-first. Track negative controls
# separately so a failed trial cannot be mistaken for a passing route.
EXPECTED = {
    5178: ((4262, 123, [(5266, 45, 10), (6107, 45, 19)], 14, 157),
           (3877, 0, [], 26, 9)),
    5182: ((4262, 145, [(5266, 45, 10), (6085, 37, 9)], 13, 162),
           (3877, 11, [(5688, 46, 30)], 18, 29)),
    5186: ((4262, 145, [(5266, 45, 10), (6085, 37, 9)], 13, 162),
           (3877, 0, [], 26, 9)),
    5190: ((4262, 2, [], 28, 0),
           (3877, 28, [], 19, 66)),
    5210: ((4262, 2, [], 28, 0),
           (3877, 28, [], 19, 66)),
    5214: ((4262, 2, [], 28, 0),
           (3877, 0, [], 26, 9)),
}


def audit(root, run):
    for bits, label in enumerate('UV'):
        rows, result = replay(root, run, label)
        if result != EXPECTED[run][bits]:
            raise ValueError(f'R{run} {label} regression trace changed {result}')
        original = (5126, 5150)[bits]
        reference = read_tables(root, original, bits, label, 764, 204, 180)[0]
        fields = (4, 5, 7)
        # Only the current-order control must reproduce the entire
        # allocator and streaming history of the natural obstruction.
        if run == 5182:
            fields += (10, 11, 19, 20, 25, 26, 51, 52, 56, 61, 63)
        for tick, (a, b) in enumerate(zip(rows, reference, strict=True)):
            if any(a[k] != b[k] for k in fields):
                raise ValueError(f'R{run} {label} differs from R{original} at {tick}')
        first, gaps, losses, minimum, refusals = result
        print(f'R{run} {label} first={first} gaps={gaps} TV={losses} '
              f'min={minimum} refusals={refusals}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('local'))
    parser.add_argument('runs', type=int, nargs='*')
    args = parser.parse_args()
    for run in args.runs or EXPECTED:
        if run not in EXPECTED:
            parser.error(f'unknown replay R{run}')
        audit(args.root, run)
