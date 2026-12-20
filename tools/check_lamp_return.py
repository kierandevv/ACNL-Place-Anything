"""Check final-slot routing after snowball clearance on the 784 KiB table route."""
import argparse
from pathlib import Path

from check_obstacle_recovery import check
from check_screen_turns import marked_frames


def pixels(root, run, lab, ffmpeg, expected):
    movie = root/f'azdense{lab}/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (5696, 5705)):
        # Compare dark lamp pixels at the horizon before and after the
        # missing table itself returns. TV programming varies on the left.
        crop = frame[:29, 266:294].astype(int)
        dark = (crop.max(axis=2) < 120).sum()
        if (expected and dark < 160) or (not expected and dark > 50):
            raise ValueError(f'{run} {lab} unexpected lamp at {t}: {dark}')
        print(run, lab, t, dark)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for bits in range(4):
        baseline = None
        for run in (3206, 3222, 3226, 3230, 3238):
            rows, retries, restored, phases = check(args.root, run, bits, None)
            activation = next(r[3] for r in rows if r[28])
            if (activation != 96 or not rows[activation][63]
                    or rows[activation-1][51] != (133848, 109272)[bits % 2]
                    or any(r[50] < 96*1024 for r in rows[110:])):
                raise ValueError(f'R{run} {bits} allocation changed')
            route = [r[5:8] for r in rows]
            if baseline is None:
                baseline = route
            elif route != baseline:
                raise ValueError(f'R{run} {bits} route changed')
            if run == 3206:
                blocked = phases[:2]
            if run in (3230, 3238):
                if phases[:2] != blocked or phases[2] != (31, 0, 0, 0):
                    raise ValueError(f'R{run} {bits} approach or recovery changed')
                if restored != (4202, 4280)[bits % 2] or retries != (4, 2)[bits % 2]:
                    raise ValueError(f'R{run} {bits} clearance timing changed')
            if args.ffmpeg and bits % 2 == 0 and run in (3206, 3230, 3238):
                pixels(args.root, run, 'UVYZ'[bits], args.ffmpeg, run != 3206)

        control = check(args.root, 3210, bits, None)
        guarded = check(args.root, 3236, bits, None)
        if control[1:] != guarded[1:]:
            raise ValueError(f'204 KiB route changed for {bits}')
    for run in (3240, 3242):
        for bits in range(4):
            check(args.root, run, bits, args.ffmpeg)


if __name__ == '__main__':
    main()
