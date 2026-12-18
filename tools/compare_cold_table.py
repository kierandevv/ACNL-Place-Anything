"""Verify two consecutive saves and cold starts of the rotated 32-piece fixture."""
import argparse
from pathlib import Path

from check_layout import check_buildings, decode, fingerprint, supports
from check_recovery import compare, inventories
from compare_turn_pickup import read


def snapshot(directory, key, generation, baseline):
    garden = (directory / 'garden_plus.dat').read_bytes()
    compare(baseline, garden)
    check_buildings(garden)
    if fingerprint(garden[0x5646:0x5646+44]) != key:
        raise ValueError('Resident changed')
    dresser = inventories(garden)['Player 1 dresser']
    slot = generation % 2
    raw = (directory / f'Outdoor-{key:08X}-{slot}.bin').read_bytes()
    gen, pieces = decode(raw, key, slot)
    if gen != generation or len(pieces) != 32 or supports(raw) != {163: 178, 179: 178}:
        raise ValueError(f'Unexpected layout or supports in generation {generation}')
    for shelf, record in pieces.items():
        if int.from_bytes(dresser[4*shelf:4*shelf+4], 'little') != record[0]:
            raise ValueError(f'Dresser mismatch at {shelf}')
    return pieces


def pose(pieces):
    def xz(slot, offset):
        _, x, z, *_ = pieces[slot]
        return ((32*x+offset) << 16) | (32*z+offset)

    return (xz(178, 32), xz(163, 16), xz(179, 16),
            *(pieces[i][3] << 14 for i in (178, 163, 179)))


def settled(rows, start, stop, expected, matrix=True):
    for t in range(start, stop):
        row = rows[t]
        if (row[0] != 32 or row[2] != 0x7ffe or row[6:12] != expected
                or (matrix and row[12] != expected[2])):
            raise ValueError(f'Wrong count, pocket, actor or TV model at sample {t}')


def pickup(rows, start, item, removed):
    if rows[start][15] != 2048 or rows[start+2][4] != 166:
        raise ValueError('Missing Y or near pickup clip')
    survivor = 7 if removed == 8 else 8
    for row in rows[start+4:]:
        if row[0] != 31 or row[2] != item or row[removed] or not row[6] or not row[survivor]:
            raise ValueError('Wrong pickup or missing survivor')


def verify(baseline, first, second, traces, left, run):
    data = baseline.read_bytes()
    key = fingerprint(data[0x5646:0x5646+44])
    seed = snapshot(first, key, 14, data)
    turned = snapshot(first, key, 15, data)
    moved = snapshot(second, key, 16, data)
    if (first / 'garden_plus.dat').read_bytes() == (second / 'garden_plus.dat').read_bytes():
        raise ValueError('No second save')
    expected = seed.copy()
    expected.update({178: (0x29f0, 40, 29, 0, 0, 0), 163: (0x2ba3, 40, 29, 2, 0, 0),
                     179: (0x2f28, 40, 30, 0, 0, 0)})
    if seed != expected:
        raise ValueError('Wrong starting table')
    turn = 3 if left else 1
    x, z = (40, 29) if left else (41, 30)
    expected.update({178: (0x29f0, 40, 29, turn, 0, 0),
                     163: (0x2ba3, 81-x, z, 4-turn, 0, 0),
                     179: (0x2f28, x, z, turn, 0, 0)})
    if turned != expected:
        raise ValueError('Unexpected change during parent turn')
    expected[179] = (0x2f28, x, 59-z, 0, 0, 0)
    if moved != expected:
        raise ValueError('Unexpected change during independent movement')

    a = read(traces / 'Pa511.bin', 840)
    settled(a, 340, 390, pose(seed), False)
    settled(a, 500, 600, pose(turned), False)
    b = read(traces / f'Pa{run}.bin', 1700)
    c = read(traces / 'Pa514.bin', 1140)
    if a[602][3] != 15 or c[902][3] != 15:
        raise ValueError('Missing save action')
    for rows in b, c:
        settled(rows, 340, 390, pose(turned))
        settled(rows, 436, 640, pose(moved)[:5] + pose(turned)[5:])
        settled(rows, 700, 900, pose(moved))
    pickup(b, 1220, 0x2f28, 8)
    d = read(traces / 'Pa515.bin', 800)
    settled(d, 340, 420, pose(moved))
    pickup(d, 420, 0x2ba3, 7)
    if any(row[8] != pose(moved)[2] or row[12] != row[8] for row in d[424:]):
        raise ValueError('TV moved during tiger pickup')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    parser.add_argument('traces', type=Path)
    parser.add_argument('--left', action='store_true')
    parser.add_argument('--run', type=int, default=513)
    verify(**vars(parser.parse_args()))
    print('32 reservations, two rotations, two cold starts and both pickups verified')
