"""Check the southbound approach to a blocked support and its return."""
import argparse
import csv
from pathlib import Path

from check_entry_tables import sample
from check_obstacle_recovery import check, phase
from check_screen_turns import marked_frames
from check_wide_recovery import audit, same_route


def approach(root, run, label, base):
    activation = 91
    if 3480 <= run <= 3494:
        activation = 88
    if 3504 <= run <= 3510:
        activation = 94 if run % 4 == 0 else 97
    result = sample(root, run, 0, label, activation, base)
    rows = result[0]
    jump = (30, 0, 0, 0)
    if run in (3442, 3576):
        jump = (22, 0, 9, 0)
    elif 3480 <= run <= 3494 or run in (3506, 3510, 3562, 3584, 3588):
        jump = (27, 0, 27, 0)
    elif run in (3496, 3498, 3508):
        jump = (27, 0, 4, 0)
    elif run == 3502:
        jump = (28, 0, 3, 0)
    if phase(rows[420:710], 3 << 34) != jump:
        raise ValueError(f'R{run} changed camera jump')
    return result


def summary(run, result):
    rows, _, restored, phases = result
    start, blocked, cleared = phases
    jump = phase(rows[420:710], 3 << 34)
    return (run, restored, start[0], start[2], jump[0], jump[2], *blocked, *cleared)


def integrated(root, base, selected, ffmpeg):
    result = approach(root, 3592, 'A', base)
    same_route(selected, result, 'integrated southbound')
    rows, _, restored, phases = result
    if restored != 4363 or phases != ((30, 0, 0, 0), (30, 0, 0, 0), (31, 0, 0, 0)):
        raise ValueError('R3592 A changed active count or restoration')
    if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in rows[2520:]):
        raise ValueError('R3592 A TV interrupted')
    for bits in range(4):
        if bits:
            before = check(root, 3412, bits, None, budget=(208, 176), table=True)
            after = sample(root, 3592, bits, 'ABCD', 93, before)
            same_route(before, after, f'wide control {bits}')
        before = check(root, 3414, bits, None, budget=(208, 176))
        after = check(root, 3594, bits, None, budget=(208, 176))
        same_route(before, after, f'single control {bits}')
    if ffmpeg:
        # Spot check the lamp and TV regions at the former pressure points.
        for run in (3412, 3592):
            movie = root/f'azdenseA/turn{run}.mkv'
            for t, frame in marked_frames(movie, ffmpeg, (3516, 3521, 3544, 3554, 4359, 4364)):
                tv = (frame[38:162, 100:184].max(axis=2) < 65).sum()
                lamp = (frame[:116, 263:318].max(axis=2) < 110).sum()
                if tv < 600 or lamp < 650:
                    raise ValueError(f'R{run} A changed TV or lamp silhouette at {t}')
    return result


def main(root, output, ffmpeg):
    base = audit(root, 0, 3412)
    refusals = [(r[3], (r[56] >> 8) & 255) for r in base[0][2520:] if r[56] & 255 == 53]
    if refusals != ([(t, 33) for t in range(3517, 3521)]
                    + [(t, 37) for t in (3524, 3532, 3533, 3534, 3542, 3543, 3544)]):
        raise ValueError('Reference model pressure changed')
    results = [summary(3412, base)]
    for first in range(3416, 3592, 16):
        for i, label in enumerate('ABCDUVYZ'):
            run = first+2*i
            trial = approach(root, run, label, base)
            if run == 3590:
                selected = trial
            results.append(summary(run, trial))
            if run in (3422, 3424, 3426, 3436, 3438, 3446, 3448, 3544, 3546, 3552, 3556) and trial[1:] != base[1:]:
                raise ValueError(f'R{run} changed reference totals')

    results.append(summary(3592, integrated(root, base, selected, ffmpeg)))
    if output:
        with output.open('w', newline='') as dst:
            writer = csv.writer(dst, lineterminator='\n')
            writer.writerow(('run', 'pair_ready', 'approach_min', 'approach_refusals',
                             'jump_min', 'jump_refusals', 'blocked_min', 'blocked_gaps',
                             'blocked_refusals', 'blocked_tv_misses', 'clear_min', 'clear_gaps',
                             'clear_refusals', 'clear_tv_misses'))
            writer.writerows(results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--csv', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.csv, args.ffmpeg)
