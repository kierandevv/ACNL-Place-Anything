"""Check TV power through three trips away and three taps per item."""
import argparse
from pathlib import Path

from compare_turn_pickup import read

ITEMS = (0x2d31, 0x2df7, 0x2e08, 0x2ea2, 0x2f28,
         0x2a5f, 0x2a6c, 0x2a75, 0x2a82, 0x2aac,
         0x2aba, 0x2bc3, 0x2c1c, 0x2c1d, 0x2d31,
         0x2d91, 0x2dc2, 0x2df7, 0x2e08, 0x2e19,
         0x2e89, 0x2ea2, 0x2f28, 0x304d, 0x3064)
SIZE = 4100


def check(rows, item, top):
    if (rows[260][2] != item or any(r[0] != item for r in rows[260:])
            or not rows[520][9] or rows[520][2] != 0x7ffe):
        raise ValueError('Missing TV or failed Display')
    vt = rows[520][7]
    for r in rows[520:700]:
        if r[3] or r[5:7] != (0, 0):
            raise ValueError('TV did not start off')
    for away, tap, state in ((700, 1450, 0), (1650, 2400, 1), (2600, 3400, 0)):
        if any(r[9] or r[13] for r in rows[away+200:away+400]):
            raise ValueError(f'Still loaded after {away}')
        first = next((t for t in range(away+400, away+500) if rows[t][9]), None)
        if first is None or rows[first][5:7] != (state, state):
            raise ValueError(f'Missing or wrong initial flags on return after {away}')
        ready = next((t for t in range(first, away+500) if rows[t][12] == 2), None)
        if ready is None or not vt:
            raise ValueError(f'No ready actor after {away}')
        for t in range(ready, tap+150):
            r = rows[t]
            expected = state ^ int(t >= tap+6)
            if (not r[9] or r[7] != vt or bool(r[13]) != top or r[12] != 2 or r[2] != 0x7ffe
                    or r[15] != int(tap <= t < tap+5) or r[3] != expected
                    or r[5:7] != (expected, expected)):
                raise ValueError(f'Power, ownership or input at {t}, expected state {expected}')
    if (rows[3752][4] != (166 if top else 37) or rows[3762][2] != item
            or rows[-1][2] != (0x29f0 if top else item) or any(rows[-1][j] for j in (9, 13))):
        raise ValueError('Pickup failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=5, help='4 5 6 7 8')
    parser.add_argument('--run', type=int, required=True)
    args = parser.parse_args()
    errors = []
    for col, folder in enumerate(args.profiles):
        log = read(folder/f'Pa{args.run}.bin', SIZE*5)
        for i, item in enumerate(ITEMS[col::5]):
            try:
                check(log[i*SIZE:(i+1)*SIZE], item, i == 0)
            except ValueError as error:
                errors.append(f'{item:04X} trial {i} {error}')
    if errors:
        raise ValueError(', '.join(errors))
    print('20 floor TVs, 5 tabletop TVs, 75 returns and 75 switches passed')


if __name__ == '__main__':
    main()
