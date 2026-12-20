"""Screen constrained model swaps against the original snowball route."""
from pathlib import Path
import argparse

from check_lamp_return import check_lamp
from check_obstacle_recovery import check


# Minimum actors, missing matrices, model refusals and missing powered TV
# samples. Each pair covers four blocked and six post-clearance walks.
TRIALS = {
    3272: ((16, 46, 61, 3), (17, 27, 56, 22)),
    3274: ((24, 0, 40, 3), (14, 132, 71, 27)),
    3276: ((21, 0, 36, 0), (31, 0, 0, 0)),
    3278: ((14, 25, 45, 0), (12, 93, 62, 14)),
    3280: ((18, 12, 49, 10), (14, 102, 89, 273)),
    3282: ((17, 28, 39, 0), (15, 72, 56, 8)),
    3284: ((25, 3, 12, 0), (16, 70, 54, 3)),
    3286: ((24, 0, 14, 0), (19, 27, 76, 13)),
    3288: ((21, 0, 16, 0), (31, 0, 0, 0)),
    3290: ((21, 0, 16, 0), (31, 0, 0, 0)),
    3292: ((20, 0, 21, 0), (31, 0, 0, 0)),
    3294: ((22, 0, 29, 0), (31, 0, 0, 0)),
    3296: ((16, 46, 35, 0), (16, 120, 76, 20)),
    3298: ((16, 46, 35, 0), (16, 120, 76, 20)),
    3300: ((16, 43, 34, 0), (12, 107, 99, 17)),
    3302: ((28, 0, 9, 0), (31, 0, 0, 0)),
    3304: ((21, 0, 16, 0), (31, 0, 0, 0)),
    3306: ((21, 0, 16, 0), (31, 0, 0, 0)),
    3308: ((28, 0, 9, 0), (31, 0, 0, 0)),
    3310: ((31, 0, 0, 0), (31, 0, 0, 0)),
}


def compare_final(root, ffmpeg):
    for bits in range(4):
        normal = check(root, 3266, bits, None)
        for run in (3322, 3334):
            rows, retries, restored, phases = check(root, run, bits, None, budget=(208, 176))
            if (retries, restored) != normal[1:3] or phases != ((31, 0, 0, 0),)*3:
                raise ValueError(f'R{run} blocked route changed for {bits}')
            if any(r[5:8] != old[5:8] for r, old in zip(rows, normal[0])):
                raise ValueError(f'R{run} player path changed for {bits}')
            if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in rows[2520:]):
                raise ValueError(f'R{run} lost TV readiness for {bits}')
            if run == 3334 and ffmpeg:
                check_lamp(root, run, bits, ffmpeg)
        if check(root, 3320, bits, None)[1:] != check(root, 3264, bits, None)[1:]:
            raise ValueError(f'204 KiB route changed for {bits}')
        old = check(root, 3328, bits, None, budget=(208, 176))
        guarded = check(root, 3338, bits, None, labels='ABCD', budget=(208, 176))
        if old[1:] != guarded[1:]:
            raise ValueError(f'Blocked table metrics changed for {bits}')
        for a, b in zip(old[0], guarded[0]):
            if (a[5:8], a[10:13], a[17:27], a[51:53], a[56]) != (b[5:8], b[10:13], b[17:27], b[51:53], b[56]):
                raise ValueError(f'Blocked table trace changed at {bits} {a[3]}')
        check(root, 3330, bits, None, budget=(208, 176))
    for run in (3344, 3346):
        for bits in range(4):
            check(root, run, bits, ffmpeg)


def main(root):
    for bits in (0, 2):
        previous = check(root, 3266, bits, None)[0]
        for base in range(3272, 3312, 4):
            run = base + bits
            labels = "ABCD" if base % 8 == 0 else "UVYZ"
            rows, _, _, phases = check(root, run, bits, None, labels=labels,
                                       budget=(208, 176))
            if any(a[5:8] != b[5:8] for a, b in zip(previous, rows)):
                raise ValueError(f'R{run} unmatched player route')
            if phases[1:] != TRIALS[run]:
                raise ValueError(f'R{run} changed walk metrics')
            other = check(root, run, bits+1, None, labels=labels,
                          budget=(208, 176))[3]
            expected = {
                3294: ((13, 57, 87, 211), (10, 210, 133, 175)),
                3304: ((27, 0, 5, 0), (31, 0, 0, 0)),
                3306: ((19, 0, 17, 9), (15, 43, 46, 0)),
            }.get(run, ((31, 0, 0, 0),)*2)
            if other[1:] != expected:
                raise ValueError(f'R{run} opposite control changed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root)
    compare_final(args.root, args.ffmpeg)
