"""Compare a flat-screen TV's path in paired EUR WA house and town captures."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_turn_pickup import read


def point(row, actor=False):
    x, z = (8, 10) if actor else (6, 7)
    return complex(value(row[x]), value(row[z]))


def compare(house, town, direction, end, *, starts=None):
    # Origin is the centre of the table. Facing north, +X is east.
    whole = end == 'whole'
    single = end == 'single'
    side = direction if end == 'outer' else -direction
    indoor = [16j, direction*16, -16j, -direction*16, 16j]
    if starts is None:
        starts = (540, 790, 1040, 1290) if whole else (540, 790)
    if len(starts) not in (2, 4):
        raise ValueError('Expected two or four quarter-turns')
    outdoor = indoor if whole else [16j, side*16, 16j, side*16, 16j]
    if single:
        # The small table is one cell. Its child never orbits the pivot.
        indoor = outdoor = [-16+16j]*5
    for i, start in enumerate(starts):
        peak = 0
        # Rotate the reference arc to the selected pivot. Use the required
        # endpoints so a wrong observed radius or turn cannot normalize away.
        rotation = 1 if single else (outdoor[i+1]-outdoor[i]) / (indoor[i+1]-indoor[i])
        for t in range(start, start+100):
            h, a = house[t], town[t]
            offset = t-start
            held = (1 if whole else 513) if offset < 80 else 0
            if 27 <= offset < 36:
                held |= 0x10000000 if direction == 1 else 0x20000000
            yaw = a[11] if whole else a[14]
            if (h[15] != held or a[15] != held or h[4] != a[4] or yaw != h[11]
                    or (not whole and a[11]) or (whole and h[14] != a[14])):
                raise ValueError(f'Input, clip or yaw mismatch at {t}')
            if 29 <= offset < 53 and h[4] != (164 if direction == 1 else 165):
                raise ValueError(f'Missing turn clip at {t}')
            step = i + int(offset >= 43)
            for row, origin, positions in ((h, 256+352j, indoor), (a, 1312+960j, outdoor)):
                if (not row[9] or not row[13] or row[2] != 0x7ffe
                        or point(row, True) != origin+positions[step]):
                    raise ValueError(f'Wrong actor position or ownership at {t}')
            if offset >= 43 and a[14] != ((i+1)*direction*0x4000 & 0xffff):
                raise ValueError(f'Unsettled TV at {t}')
            expected = (point(h)-(256+352j)-indoor[i])*rotation
            actual = point(a)-(1312+960j)-outdoor[i]
            if single and (abs(expected) > .0001 or abs(actual) > .0001):
                raise ValueError(f'Single-cell model drifted at {t}')
            peak = max(peak, abs(actual-expected))
        if peak > .0001:
            raise ValueError(f'TV arc error {peak} at turn {i+1}')
        yield peak


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('end', choices=['whole', 'inner', 'outer'])
    parser.add_argument('house', type=Path)
    parser.add_argument('town', type=Path)
    parser.add_argument('--left', action='store_true')
    args = parser.parse_args()
    size = 1600 if args.end == 'whole' else 1000
    peaks = list(compare(read(args.house, size), read(args.town, size),
                         -1 if args.left else 1, args.end))
    print(f'{len(peaks)} turns, peak centre error {max(peaks):.8f}')
