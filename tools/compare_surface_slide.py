"""Compare TV slides to indoor table travel and check the rotated 32-actor saves."""
import argparse
from pathlib import Path

from check_layout import decode, fingerprint, supports
from check_recovery import compare
from service_saves import snapshot
from compare_drag import value
from compare_eject import read


def motion(room, town, start, pull, independent, south=False):
    reference = 790 if pull else 540
    direction = -1 if south else 1
    peak = 0
    for offset in range(-10, 100):
        r, t = room[reference+offset], town[start+offset]
        buttons = (513 if independent else 1) if 0 <= offset < 80 else 0
        indoor = buttons
        if 27 <= offset < 36:
            indoor |= 0x80000000 if pull else 0x40000000
            buttons |= 0x80000000 if pull != south else 0x40000000
        if r[15] != indoor or t[15] != buttons:
            raise ValueError(f'Wrong input at {start+offset}')
        if any(row[2] != 0x7ffe or row[12] != 2
               or not row[9] or not row[13] for row in (r, t)):
            raise ValueError(f'Missing ownership or actor at {start+offset}')
        # The room moves the support even with L held. Remove just
        # the walking step for a child moving on a fixed table.
        clip = 159 if independent and 35 <= offset < 60 else r[4]
        if t[4] != clip or (29 <= offset < 35 and r[4] != (160 if pull else 162)):
            raise ValueError(f'Unexpected motion at {start+offset}')
        if independent:
            if value(t[5]) != 960+47*direction or value(t[6]) != 960 or value(t[11]) != 960:
                raise ValueError(f'Moved player or support at {start+offset}')
        elif any(abs(value(t[k])-608-value(r[k])) > .0001 for k in (5, 6, 11)):
            raise ValueError(f'Whole table mismatch at {start+offset}')
        target = 16 if (pull == (offset >= 57)) else -16
        if value(r[10]) != 352+target or value(t[10]) != 960+direction*target:
            raise ValueError(f'Wrong commit at {start+offset}')
        error = abs(value(t[7])-960-direction*(value(r[7])-352))
        if error > .0003:
            raise ValueError(f'TV travel differs by {error} at {start+offset}')
        peak = max(peak, error)
    return peak


def pickup(rows):
    for t in range(1060, 1150):
        if (rows[t][2] != (0x7ffe if t < 1064 else 0x2f28)
                or rows[t][4] != (166 if 1062 <= t < 1092 else 12)
                or not rows[t][13] or bool(rows[t][9]) != (t < 1071)):
            raise ValueError(f'Unexpected pickup at {t}')


def fresh(profiles, wide):
    for run in (wide, 1078):
        for side in ('AC', 'BD'):
            room, town = [read(profiles[n]/f'Pa{run}.bin', 1200) for n in side]
            peak = max(motion(room, town, t, t == 790, run == 1078 or side == 'AC')
                       for t in (540, 790))
            if run == 1078:
                pickup(room)
                pickup(town)
            print(f'R{run} {side} peak {peak:.7f}')


def cold(reference, folder, before, after, south):
    garden = (before/'garden_plus.dat').read_bytes()
    key = fingerprint(garden[0x5646:0x5646+44])
    _, _, prior, _ = snapshot(before, key, 15, 32)
    saved, _, current, pending = snapshot(after, key, 16, 32)
    compare(garden, saved)
    if ((after/f'Outdoor-{key:08X}-1.bin').read_bytes() != prior
            or pending[1816:1824] != saved[0xa0:0xa4]+saved[0x6c28:0x6c2c]
            or any(supports(raw) != {163: 178, 179: 178} for raw in (prior, current))):
        raise ValueError('Changed fallback, mismatched stamp or lost support')
    _, expected = decode(prior, key, 1)
    _, actual = decode(current, key, 0)
    x, z, turn = (40, 29, 3) if south else (41, 30, 1)
    if expected[179] != (0x2f28, x, z, turn, 0, 0):
        raise ValueError('Missing rotated TV')
    expected[179] = (0x2f28, x, 59-z, turn, 0, 0)
    if actual != expected:
        raise ValueError('Incorrect save after three slides')
    first, second = [read(folder/f'Pa{run}.bin', 1540) for run in (1081, 1082)]
    if first[1300][15] != 8 or first[1302][3] != 15:
        raise ValueError('Missing Start or save action')
    if any(r[0] != 0xffffffff for r in first[530:1300]+second[530:1060]):
        raise ValueError('Missing actors')
    result = [motion(reference, first, t, t == 790, True, south) for t in (540, 790, 1040)]
    result.append(motion(reference, second, 540, True, True, south))
    pickup(second)
    for t in range(680, 1060):
        if second[t][14] != int(t < 816):
            raise ValueError(f'Incorrect TV power after pull at {t}')
    if any(r[0].bit_count() != 31 or r[2] != 0x2f28 for r in second[1080:]):
        raise ValueError('Missing returned TV or extra actor')
    return max(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='Trace directories A B C D')
    parser.add_argument('--wide', type=int, default=1077)
    parser.add_argument('--cold', nargs=4, type=Path, metavar=('BEFORE', 'AFTER', 'Y', 'Z'))
    args = parser.parse_args()
    fresh(dict(zip('ABCD', args.profiles)), args.wide)
    if args.cold:
        before, after, y, z = args.cold
        for south, (n, folder) in enumerate(zip('YZ', (y, z))):
            reference = read(args.profiles[south]/'Pa1078.bin', 1200)
            peak = cold(reference, folder, before/'EF'[south], after/n/'1081', bool(south))
            print(f'{n} rotated table peak {peak:.7f}')


if __name__ == '__main__':
    main()
