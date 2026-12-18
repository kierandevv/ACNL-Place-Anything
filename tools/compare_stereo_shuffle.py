"""Compare tabletop Shuffle, Stop and replay in two four-pair trials."""
import argparse
from pathlib import Path

from compare_turn_pickup import read


def check(house, town, col, extra):
    item = (0x2a95, 0x2c4a, 0x2c4b, 0x2c4c)[col]
    # First and second playback modes. None denotes silence.
    initial = extra or col < 2
    final = ((True, True, False, None) if extra else (None, True, True, False))[col]
    for rows in (house, town):
        if (rows[520][0] != item or rows[520][9] != 0x8ea4a4 or rows[520][2] != 0x7ffe
                or rows[1674][2] != item or rows[-1][2] != 0x29f0):
            raise ValueError('Placement or pickup')
        for t, mode in ((750, initial), (930, False if not extra and col == 3 else None),
                        (1250, final)):
            if (rows[t][3], rows[t][11]) != (0 if mode is None else 5, int(bool(mode))):
                raise ValueError(f'Unexpected playback mode at {t}')
        if extra and col == 2 and rows[1250][13] != 0:
            raise ValueError('First row did not start')
    for t in range(520, 1900):
        h, a = house[t], town[t]
        if (any(h[k] != a[k] for k in (0, 2, 3, 4, 6, 8, 9, 11, 12, 15))
                or bool(h[14]) != bool(a[14])
                or (196 if h[7] in (67, 98) else h[7]) != a[7]):
            raise ValueError(f'Actor, audio, input or pickup at {t}')
        # Shuffle publishes one poll before the flag. Independent random
        # choices are valid, but both must stay on one registered song.
        if h[11] or (t < 1899 and house[t+1][11]):
            for rows in (house, town):
                song = rows[t][13]
                if song >= 5 or (rows[t-1][11] and song != rows[t-1][13]):
                    raise ValueError(f'Invalid shuffle selection at {t}')
        elif h[13] != a[13]:
            raise ValueError(f'Song at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=8, type=Path, help='A B C D U V Y Z')
    parser.add_argument('--runs', type=int, nargs=2, required=True, metavar=('BASIC', 'EXTRA'))
    args = parser.parse_args()
    errors = []
    for extra, run in enumerate(args.runs):
        for col in range(4):
            pair = args.profiles[2*col:2*col+2]
            try:
                check(*(read(d/f'Pa{run}.bin', 1900) for d in pair), col, extra)
            except ValueError as exc:
                errors.append(f'{run} pair {col+1} {exc}')
    if errors:
        raise ValueError(', '.join(errors))
    print('8 Shuffle and playback pairs passed')


if __name__ == '__main__':
    main()
