"""Check single-tile replacement on the 204 KiB TV fallback in both directions."""
import argparse
from pathlib import Path

from check_obstacle_recovery import check, phase
from check_screen_turns import marked_frames
from check_wide_recovery import same_route

CLEAN = (31, 0, 0, 0)
EXCLUDED = 1 << 20


def trial(root, run, bits, label, baseline, activation=93):
    result = check(root, run, bits, None, labels=label*4, table=False, budget=(204, 180), activation=activation)
    rows = result[0]
    if next(r[3] for r in rows if r[52]) != activation or (activation == 93 and rows[93][51] != 150232):
        raise ValueError(f'R{run} {label} opening changed')
    if any(r[5:8] != old[5:8] for r, old in zip(rows, baseline[0])):
        raise ValueError(f'R{run} {label} player path changed')
    return result


def picture(root, run, label, ffmpeg):
    movie = root/f'azdense{label}/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (3961, 3965, 3971, 3977)):
        if (frame[40:144, 260:330].max(axis=2) < 110).sum() < 500:
            raise ValueError(f'R{run} {label} missing desk lamp at {t}')
        # The same cream cushion has a much weaker blue channel at dawn.
        # Contrast with the blue snow and check the empty frame as a control.
        cushion = frame[180:240, 113:170].astype(int)
        cream = ((cushion[:, :, 0] > 190) & (cushion[:, :, 1] > 170)
                 & (cushion[:, :, 0] > cushion[:, :, 2])).sum()
        if t <= 3965 and cream > 50:
            raise ValueError(f'R{run} {label} unexpected cushion before entry at {t}')
        if t >= 3971:
            table = frame[194:240, 245:320].astype(int)
            orange = ((table[:, :, 0]-table[:, :, 2] > 60) & (table[:, :, 0] > 180)).sum()
            if orange < 1200 or cream < 350:
                raise ValueError(f'R{run} {label} missing table or cushion at {t}')


def integrated(root, bits, baseline, selected, ffmpeg):
    label = 'ABCD'[bits]
    result = trial(root, 3676, bits, label, baseline, 93 if bits % 2 else 96)
    rows, retries, restored, phases = result
    if selected is not None:
        same_route(selected, result, f'204 KiB repeat {label}')
    if (retries, restored) != baseline[1:3] or phases != (CLEAN,)*3:
        raise ValueError(f'R3676 {label} recovery changed')
    if phase(rows[420:710], EXCLUDED) != CLEAN:
        raise ValueError(f'R3676 {label} camera change')
    if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in rows[2520:]):
        raise ValueError(f'R3676 {label} TV interrupted')
    if ffmpeg and bits % 2:
        picture(root, 3186, 'UVYZ'[bits], ffmpeg)
        picture(root, 3676, label, ffmpeg)
    same_route(check(root, 3594, bits, None, budget=(208, 176)),
               check(root, 3678, bits, None, budget=(208, 176)), f'208 KiB single {label}')


def main(root, ffmpeg):
    for bits, label in enumerate('UVYZ'):
        baseline = check(root, 3186, bits, None)
        selected = None
        if bits < 2:
            groups = (3596,) if bits else (3612, 3628, 3644, 3660)
            for first in groups:
                for i, profile in enumerate('ABCDUVYZ'):
                    activation = (90, 90, 96, 96, 96, 99, 99, 99)[i] if first == 3660 else 93
                    run = first+2*i
                    result = trial(root, run, bits, profile, baseline, activation)
                    if run in (3596, 3666):
                        selected = result
        integrated(root, bits, baseline, selected, ffmpeg)
        same_route(check(root, 3592, bits, None, budget=(208, 176), table=True),
                   check(root, 3680, bits, None, budget=(208, 176), table=True),
                   f'208 KiB wide {label}')
        check(root, 3682, bits, ffmpeg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
