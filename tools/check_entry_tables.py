"""Compare memory and attachment timing with a table blocked at town entry."""
import argparse
from pathlib import Path

from check_obstacle_recovery import check, phase
from check_wide_recovery import audit, same_route
from check_screen_turns import marked_frames


def sample(root, run, bits, labels, activation, base):
    result = check(root, run, bits, None, labels=labels, table=True,
                   budget=(208, 176), activation=activation)
    rows = result[0]
    if next(r[3] for r in rows if r[52]) != activation:
        raise ValueError(f'R{run} {bits} changed secondary timing')
    if next(r[3] for r in rows if r[63]) != (149, 7, 7, 169)[bits]:
        raise ValueError(f'R{run} {bits} changed obstruction timing')
    changed = [a[3] for a, b in zip(rows, base[0]) if a[5:8] != b[5:8]]
    # The rejected northbound floor trial lost the reference path mid-walk.
    expected = list(range(5995, 6720)) if (run, bits) == (3390, 1) else []
    if changed != expected or result[1] != base[1]:
        raise ValueError(f'R{run} {bits} changed approach or retries')
    return result


def screen(root, run, bits, base):
    pair = ('AB', 'CD', 'UV', 'YZ')[((run-3388)//2) % 4]
    activation = 93 if 3398 <= run <= 3402 else (96 if bits == 1 else 99)
    return sample(root, run, bits, '-' + pair + '-', activation, base)


def lamps(root, bits, ffmpeg):
    label = 'ABCD'[bits]
    times = (3560, 5244, 6090) if bits == 1 else (6540, 6549)
    for run in (3380, 3412):
        movie = root/f'azdense{label}/turn{run}.mkv'
        for t, frame in marked_frames(movie, ffmpeg, times):
            # Desk lamp shade and stand in the upper right. In the old
            # recording the lamp has already popped in by 6549.
            dark = (frame[:53, 263:318].max(axis=2) < 110).sum()
            expected = run == 3412 or t == 6549
            if (expected and dark < 250) or (not expected and dark > 150):
                raise ValueError(f'R{run} {label} desk lamp changed at {t}, {dark} pixels')
            print(run, label, t, dark)


def main(root, ffmpeg):
    clean = (30, 0, 0, 0)
    approach = (31, 0, 0, 0)
    for bits in range(4):
        base = audit(root, bits, 3380)
        early = sample(root, 3384, bits, 'ABCD', (91, 96, 96, 93)[bits], base)
        late = sample(root, 3386, bits, 'UVYZ', (91, 99, 102, 93)[bits], base)
        current = sample(root, 3412, bits, 'ABCD', (91, 93, 93, 93)[bits], base)
        same_route(check(root, 3382, bits, None, budget=(208, 176)),
                   check(root, 3414, bits, None, budget=(208, 176)), f'single {bits}')
        if bits != 2:
            same_route(base, early, f'early {bits}')
        if bits in (0, 3):
            same_route(base, late, f'late {bits}')
            same_route(base, current, f'late obstruction {bits}')
            continue
        for run in range(3388, 3404, 2):
            trial = screen(root, run, bits, base)
            if run == (3398 if bits == 1 else 3400):
                same_route(trial, current, f'entry {bits}')
        rows, _, returned, phases = current
        cleared = clean if bits == 1 else (30, 3, 0, 0)
        if returned != base[2] or phases != (approach, clean, cleared):
            raise ValueError(f'Changed entry or walk totals for {bits}')
        excluded = 3 << (34 if bits == 1 else 10)
        if phase(rows[420:710], excluded) != approach or phase(rows[4203:]) != approach:
            raise ValueError(f'Unexpected model gap or refusal for {bits}')
        if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in rows[2520:]):
            raise ValueError(f'Powered TV interrupted for {bits}')
        if ffmpeg:
            lamps(root, bits, ffmpeg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
