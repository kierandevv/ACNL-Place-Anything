"""Pair judge's bell reaction interruptions on the EUR WA test profile."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_eject import read

DELAYS = (10, 40, 60, 80, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 99, 105)
SPAN = 560


def check(room, town, variant, delay):
    when = 272+delay
    button = (2048, 2048, 0x10000000, 0x20000000, 1, 1)[variant]
    length = (1, 4, 12, 12, 5, 5)[variant]
    transfer = when+1+int(delay <= 90) if variant < 2 else 484
    peak = 0
    for rows in (room, town):
        if (rows[279][4] != 619 or not rows[279][9] or rows[-1][9]
                or any(r[15] != button for r in rows[when:when+length])):
            raise ValueError('Missing reaction, input or cleanup')
        if variant in (2, 3) and not any(r[3] == 13 for r in rows[when:when+18]):
            raise ValueError('No walk')
        if variant >= 4 and (any(r[4] == 159 for r in rows[when:464]) != (delay >= 93)):
            raise ValueError('Repeat boundary')
    for t in range(260, SPAN):
        a, b = room[t], town[t]
        if (a[0] != 0x2b22 or b[0] != a[0] or a[2] != b[2]
                or a[2] != (0x7ffe if t < transfer else 0x2b22)
                or a[4:6] != b[4:6] or a[8] != delay or b[8] != delay
                or a[10] != variant or a[10:13] != b[10:13] or a[15] != b[15]
                or bool(a[9]) != bool(b[9])):
            raise ValueError(f'Actor, pocket, clip, yaw or input at {t}')
        peak = max(peak, abs(value(a[6])+1056-value(b[6])),
                   abs(value(a[7])+608-value(b[7])))
    if peak > .002:
        raise ValueError(f'Position difference {peak}')
    return peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D trace directories')
    parser.add_argument('--first', type=int, default=1135)
    args = parser.parse_args()
    for phase in range(3):
        run = args.first+phase
        peak = 0
        for col in (0, 1):
            logs = [read(p/f'Pa{run}.bin', len(DELAYS)*SPAN) for p in args.profiles[col::2]]
            for j, delay in enumerate(DELAYS):
                room, town = (log[j*SPAN:(j+1)*SPAN] for log in logs)
                try:
                    peak = max(peak, check(room, town, phase*2+col, delay))
                except ValueError as exc:
                    raise ValueError(f'R{run} column {col} delay {delay}: {exc}') from exc
        print(f'R{run} matched 32 trials, maximum position difference {peak:.6f}')


if __name__ == '__main__':
    main()
