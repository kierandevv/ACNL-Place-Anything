"""Check isolated snowball footprint replays on private EUR WA Azahar saves."""
import argparse
from pathlib import Path

from check_dual_tables import (compare_masked_input, mask, near_gaps, point, read_tables, tv_losses,
                               verify_bank_route, verify_openings, verify_tv_source)


def profiles(run):
    return 'AB' if run in (5242, 5250) else 'UV'


def replay(root, run, label):
    fourth = run in (5242, 5246)
    bits = profiles(run).index(label)
    rows, links, _, seen = read_tables(root, run, bits, label, 764, 204, 180)
    folder = root/f'azdense{label}/user/sdmc/Vapecord'
    verify_bank_route(rows)
    verify_openings(folder/f'Hp{run}.bin', rows, {})
    if not links or seen != 48 or max(r[63] for r in rows) != 3 + fourth:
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
        if fourth:
            if (r[31] != ((1360 | (1328 << 16)) if tick < 4320 else 0)
                    or tick < 4320 and mask(r, 10) & (3 << 42)):
                raise ValueError(f'R{run} {label} fourth obstruction at {tick}')
        if tick < release and mask(r, 10) & blocked:
            raise ValueError(f'R{run} {label} early restore at {tick}')
        for k, slot, z in ((34, 57, 1200), (26, 13, 1072)):
            if (point(r, slot)[:2] != ((1392, z) if tick < 4200 else (0, 0))
                    or tick < 4200 and mask(r, 10) & (3 << k)):
                raise ValueError(f'R{run} {label} visitor overlap at {tick}')
        if r[61]:
            codes.add(r[61])
    expected_codes = {547, 539, 257+record}
    if fourth:
        expected_codes.add(299)
        restored = tuple(next((r[3] for r in rows if mask(r, 25) & (1 << k)), None)
                         for k in (42, 43))
        if restored != ((4396, 4398), (4324, 4326))[bits]:
            raise ValueError(f'R{run} {label} fourth table or lamp timing {restored}')
    if codes != expected_codes:
        raise ValueError(f'R{run} {label} unexpected obstruction codes {codes}')
    first = next(r[3] for r in rows if mask(r, 10) & (1 << record))
    gaps = near_gaps(rows[2520:], 34, 26, 4200)
    # Exclude only the deliberately blocked records while the point is active.
    free_gaps = sum(
        (t >= release or not blocked & (1 << k))
        and not (fourth and t < 4320 and k in (42, 43))
        for k, ticks in gaps.items() for t in ticks
    )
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
    5242: ((4262, 2, [], 28, 0),
           (3878, 6, [], 21, 24)),
    5246: ((4262, 2, [], 28, 0),
           (3878, 6, [], 21, 24)),
    5250: ((4262, 145, [(5266, 45, 10), (6085, 37, 9)], 13, 162),
           (3877, 11, [(5688, 46, 30)], 18, 29)),
    5254: ((4262, 2, [], 28, 0),
           (3877, 0, [], 26, 9)),
    5310: ((4262, 2, [], 28, 0),
           (3877, 0, [], 26, 9)),
    5502: ((4262, 2, [], 28, 0),
           (3877, 0, [], 26, 9)),
    5374: ((4262, 2, [], 28, 0),
           (3877, 0, [], 26, 9)),
}


def compare_sources(root):
    # Same 204 KiB secondary bank on both sides. A/B and U/V use the
    # winter points. C/Y isolate the direction check on a clear walk.
    for bits, (before, after) in enumerate(zip('ABC', 'UVY')):
        pair = []
        for run, label in ((5250, before), (5254, after)):
            rows = read_tables(root, run, bits, label, 764, 204, 180)[0]
            verify_tv_source(rows, tv_losses(rows))
            if bits == 2:
                verify_bank_route(rows)
                verify_openings(root/f'azdense{label}/user/sdmc/Vapecord/Hp{run}.bin', rows, {})
                if (tv_losses(rows) or any(r[55] or r[16] for r in rows)
                        or sum((r[56] & 255) == 53 for r in rows[4200:]) != 31):
                    raise ValueError(f'R{run} {label} clear-route regression')
            pair.append(rows)
        for tick, (a, b) in enumerate(zip(*pair, strict=True)):
            if any(a[k] != b[k] for k in (4, 5, 7)):
                raise ValueError(f'{before}/{after} player route at {tick}')
            if a[62] & 65535 and any(a[k] != b[k] for k in (6, 8, 9, 62)):
                raise ValueError(f'{before}/{after} changed audio projection at {tick}')
            if bits == 2 and any(a[k] != b[k] for k in (10, 11, 19, 20, 25, 26, 51, 52, 56)):
                raise ValueError(f'{before}/{after} changed clear-route order at {tick}')


def audit(root, run):
    for bits, label in enumerate(profiles(run)):
        rows, result = replay(root, run, label)
        if result != EXPECTED[run][bits]:
            raise ValueError(f'R{run} {label} regression trace changed {result}')
        # Removing table 42 changes the player's turn. Compare the
        # complete four-obstruction walk to its own paired control.
        original = 5242 if run == 5246 else (5126, 5150)[bits]
        reference = read_tables(root, original, bits, profiles(original)[bits], 764, 204, 180)[0]
        fields = (4, 5, 7)
        # Only the current-order control must reproduce the entire
        # allocator and streaming history of the natural obstruction.
        if run == 5182:
            fields += (10, 11, 19, 20, 25, 26, 51, 52, 56, 61, 63)
        if run == 5242:
            first = next((i for i, (a, b) in enumerate(zip(rows, reference, strict=True))
                          if any(a[k] != b[k] for k in fields)), None)
            if first != (3018, 3438)[bits]:
                raise ValueError(f'R{run} {label} changed first turn difference {first}')
            reference = reference[:first]
            compare = rows[:first]
        else:
            compare = rows
        for tick, (a, b) in enumerate(zip(compare, reference, strict=True)):
            if any(a[k] != b[k] for k in fields):
                raise ValueError(f'R{run} {label} differs from R{original} at {tick}')
        first, gaps, losses, minimum, refusals = result
        if run == 5502:
            advert, news = ((985, 2780), (680, 2475))[bits]
            verify_tv_source(rows, source_changes=(advert, news))
            for r in rows[567:]:
                tick = r[3]
                if tick < advert:
                    shown, frame = 14, tick-567
                elif tick < news:
                    # The last commercial call already has a reset frame.
                    shown, frame = 20, 0 if tick == news-1 else (tick-advert) % 451
                else:
                    shown, frame = 2, (tick-news) % 601
                if (r[62] >> 24, r[9]) != (shown, frame):
                    raise ValueError(f'R5502 {label} TV timeline at {tick}')
        if run == 5374:
            verify_tv_source(rows, programme=(255,))
        if run == 5310:
            compare_masked_input(root, rows, label, 5278, bits)
        if run in (5250, 5254, 5310):
            verify_tv_source(rows, losses)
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
    if not args.runs or {5250, 5254}.issubset(args.runs):
        compare_sources(args.root)
