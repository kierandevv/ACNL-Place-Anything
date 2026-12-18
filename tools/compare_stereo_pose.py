"""Compare native stereo phases and playback on floor and tabletop."""
import argparse
from pathlib import Path

from compare_turn_pickup import read

ITEMS = (0x2a4b, 0x2a5e, 0x2a95, 0x2adb, 0x2b82, 0x2c46, 0x2c47, 0x2c48,
         0x2c49, 0x2c4a, 0x2c4b, 0x2c4c, 0x2c4d, 0x2c4e, 0x2c4f, 0x2c50,
         0x2cfe, 0x2d61, 0x2d8a, 0x2dae, 0x2def, 0x2e18, 0x2e94, 0x2e96,
         0x30a0, 0x30c5, 0x2a95, 0x2c4a, 0x2c4b, 0x2c4c, 0x2c4d, 0x2e96)
SIZE = 1900


def check(house, town, item, top):
    for rows in (house, town):
        if (rows[520][0] != item or rows[520][2] != 0x7ffe
                or rows[1674][2] != item or rows[-1][2] != (0x29f0 if top else item)
                or rows[1672][4] != (166 if top else 37)):
            raise ValueError('Placement or pickup')
        for tick, phase in ((520, 0), (667, 4), (684, 5), (851, 0), (1092, 4),
                            (1109, 5), (1316, 0), (1323, 4), (1340, 5)):
            if rows[tick][3] != phase or rows[tick][9] != 0x8ea4a4:
                raise ValueError(f'Unexpected phase or actor at {tick}')
    for tick in (666, 1091, 1322):
        if house[tick][3] != 3 or house[tick][12] != 0x101:
            raise ValueError(f'Missing indoor preparation at {tick}')
    preparation = []
    for t in range(520, SIZE):
        h, a = house[t], town[t]
        if (any(h[k] != a[k] for k in (0, 2, 4, 6, 8, 9, 13, 15))
                or bool(h[14]) != bool(a[14])
                or (196 if h[7] in (67, 98) else h[7]) != a[7]):
            raise ValueError(f'Controls, player, playback or transfer at {t}')
        if h[3] != a[3] or h[12] != a[12]:
            if (h[3], a[3], h[12], a[12]) != (3, 0, 0x101, 0):
                raise ValueError(f'Unexpected phase/flag mismatch at {t}')
            preparation.append(t)
    if preparation and preparation != [666, 1091, 1322]:
        raise ValueError(f'Unexpected preparation ticks {preparation}')
    return len(preparation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--run', required=True, type=int)
    parser.add_argument('--repeat', type=int, help='Use a fresh outdoor run for the final five sets')
    args = parser.parse_args()
    errors = []
    differences = 0
    for col in range(4):
        pair = args.profiles[2*col:2*col+2]
        logs = [read(d/f'Pa{args.run}.bin', SIZE*8) for d in pair]
        repeat = read(args.profiles[4+col]/f'Pa{args.repeat}.bin', SIZE*5) if args.repeat else None
        for i, item in enumerate(ITEMS[col::4]):
            a, b = (log[i*SIZE:(i+1)*SIZE] for log in logs)
            if repeat and i >= 3:
                b = repeat[(i-3)*SIZE:(i-2)*SIZE]
            try:
                differences += check(a, b, item, i*4+col >= 26)
            except ValueError as exc:
                errors.append(f'{item:04X} trial {i} {exc}')
    if errors:
        raise ValueError(', '.join(errors))
    if differences:
        raise ValueError(f'{differences} preparation polls differ')
    print(f'32 pairs, {differences} preparation polls differ')


if __name__ == '__main__':
    main()
