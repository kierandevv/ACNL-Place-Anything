"""Check paired diagonal pickup at forced, fractional and exact coordinates."""
import argparse
from pathlib import Path

from compare_display import blocks
from compare_pickup import capture

CONTACT = (26.6065673828125, 26.60662841796875)
EDGE = 26.606689453125


def read(folder, version, sign, town):
    rows = list(blocks((folder/f'Pa{version}.bin').read_bytes()))
    if len(rows) != 10:
        raise ValueError('Expected ten pickup tests')
    result = []
    for i, (batch, distance) in enumerate(zip(rows, (22, EDGE, 26.625, 27, 28, 30, 32, 34, 36, 38))):
        x = z = distance
        if version == 1543 and i == 0:
            x, z = CONTACT
        if version == 1542 and i == 1 and sign < 0 and not town:
            x = 26.606704711914062
        contact = (sign*x, z)
        if i == 0 and town:
            contact = (sign*CONTACT[0], CONTACT[1])
        if i == 9 and not town:
            contact = (sign*37.393402099609375, 37.393402099609375)
        hit, _, _ = capture(batch, (x, z, 32768), sign, contact=contact)
        if hit != (i < 7):
            raise ValueError(f'{folder} R{version} trial {i} unexpected start or result')
        result.append([r[5] for r in batch[272:372]])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='U V Y Z')
    paths = parser.parse_args().profiles
    for sign, house, town in ((1, *paths[:2]), (-1, *paths[2:])):
        for version in (1542, 1543):
            a = read(house, version, sign, False)
            b = read(town, version, sign, True)
            different = [sum(x != y for x, y in zip(p, q)) for p, q in zip(a, b)]
            expected = [0]*10
            if version == 1542:
                expected[0] = 99
                if sign < 0:
                    expected[1] = 91
            if different != expected:
                raise ValueError(f'Unexpected yaw differences {different}')
            print(f'R{version} side {sign:+}, 7 hits, 3 misses, unequal yaw polls {different}')


if __name__ == '__main__':
    main()
