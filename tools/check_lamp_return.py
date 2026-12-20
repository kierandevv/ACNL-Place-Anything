"""Compare TV and desk lamp continuity during and after a snowball obstruction."""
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


def blocked_tv(root, bits, ffmpeg):
    previous, _, _, baseline = check(root, 3238, bits, None)
    for run in (3246, 3250, 3254, 3262, 3266):
        rows, _, restored, phases = check(root, run, bits, None)
        if any(r[5:8] != before[5:8] for r, before in zip(rows, previous)):
            raise ValueError(f'R{run} {bits} route changed')
        if run >= 3254:
            expected = ((31, 0, 0, 0),)*3 if bits % 2 else baseline
            if phases != expected or restored != (4202, 4280)[bits % 2]:
                raise ValueError(f'R{run} {bits} obstructed route changed')
            first = next(r for r in rows if r[28])
            if (first[3], first[51]) != ((93, 150232) if bits % 2 else (96, 133848)):
                raise ValueError(f'R{run} {bits} unexpected secondary timing')
            if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in rows[2520:]):
                raise ValueError(f'R{run} {bits} TV lost power, registration or matrix')
            if ffmpeg and run == 3266:
                lab = 'UVYZ'[bits]
                if bits % 2:
                    movie = root/f'azdense{lab}/turn{run}.mkv'
                    for t, frame in marked_frames(movie, ffmpeg, (3560,)):
                        if (frame[:29, 266:294].max(axis=2) < 120).sum() < 160:
                            raise ValueError(f'R{run} {lab} northbound lamp absent at {t}')
                else:
                    pixels(root, run, lab, ffmpeg, True)
        elif bits % 2:
            misses = [r[3] for r in rows[2520:] if not (r[19] & r[25] & (1 << 21))]
            start, count = (3164, 4) if run == 3246 else (3177, 3)
            if misses != list(range(start, start+count)):
                raise ValueError(f'R{run} {bits} control changed')
    _, _, _, control = check(root, 3236, bits, None)
    if check(root, 3264, bits, None)[3] != control:
        raise ValueError(f'204 KiB approach changed for {bits}')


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
        blocked_tv(args.root, bits, args.ffmpeg)
    for run in (3240, 3242, 3268, 3270):
        for bits in range(4):
            check(args.root, run, bits, args.ffmpeg)


if __name__ == '__main__':
    main()
