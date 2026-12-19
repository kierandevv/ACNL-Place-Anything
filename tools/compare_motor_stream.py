"""Check class 7 Display, three stream returns, toggles and pickup in EUR WA."""
import csv
from pathlib import Path
import sys

from compare_turn_pickup import read

ITEMS = (0x2b3c, 0x2c2a, 0x309c, 0x2c3f, 0x2c7b, 0x2d0e, 0x2d2a, 0x2d71,
         0x2d75, 0x2d9b, 0x2e9c, 0x2ee3, 0x2efd, 0x2f38, 0x306b, 0x3038)
WALL = {0x2d71, 0x2d75}
SIZE = 4100


def defaults(folders):
    states = {}
    with (Path(__file__).resolve().parents[1]/'docs/floor-catalog.csv').open() as f:
        for row in csv.DictReader(f):
            item = int(row['item'], 16)
            if item not in ITEMS:
                continue
            i, col = divmod(int(row['index']), 2)
            run = int(row['run'])
            for profile in 'ABCD'[col::2]:
                data = read(folders[profile]/f'Pa{run}.bin', (33 if run == 1332 else 40)*360)
                r = data[i*360+260]
                if (r[0] != item or not r[9] or r[5] != 2 or r[6] not in (0, 1)
                        or r[6] != states.setdefault(item, r[6])):
                    raise ValueError(f'Unconfirmed Display default for {item:04X}')
    if set(states) != set(ITEMS)-WALL:
        raise ValueError('Missing floor reference')
    return states


def check(rows, item, initial):
    top = item in ITEMS[:3]
    if rows[260][2] != item or any(r[0] != item for r in rows[260:]):
        raise ValueError('Wrong fixture')
    if item in WALL:
        # The first option is the normal ground drop. Y retrieves the leaf.
        if any(r[9] or r[2] != (0x7ffe if 399 <= t < 3758 else item)
               for t, r in enumerate(rows[260:], 260)):
            raise ValueError('Unexpected wall actor or pocket transfer')
        return
    vt = rows[520][7]
    if not vt or any(r[3] != initial or r[5:7] != (initial, initial) or not r[9]
                     for r in rows[398:700]):
        raise ValueError('Wrong Display state')
    for away, tap in ((700, 1450), (1650, 2400), (2600, 3400)):
        if any(r[9] or r[13] for r in rows[away+200:away+400]):
            raise ValueError('Actors never streamed out')
        first = next((t for t in range(away+400, away+500) if rows[t][9]), None)
        if first is None or rows[first][5:7] != (initial, initial):
            raise ValueError(f'Wrong initial switch bits on return after {away}')
        ready = next((t for t in range(first, away+500) if rows[t][12] == 2), None)
        if ready is None:
            raise ValueError('Actor never became ready')
        for t in range(ready, tap+150):
            r = rows[t]
            on = initial ^ int(t >= tap+6)
            state = 2 if initial and tap+6 <= t < tap+16 else on
            if (r[3] != state or r[5:7] != (on, on) or r[2] != 0x7ffe
                    or r[7] != vt or r[11] != vt-0x26e08+0x684c or r[12] != 2
                    or not r[9] or bool(r[13]) != top or r[15] != int(tap <= t < tap+5)):
                raise ValueError(f'Power or ownership mismatch at {t}')
        initial ^= 1
    if (rows[3752][4] != (166 if top else 37) or rows[3762][2] != item
            or rows[-1][2] != (0x29e5 if top else item) or rows[-1][9] or rows[-1][13]):
        raise ValueError('Pickup failed')


if __name__ == '__main__':
    folders = {n: Path(sys.argv[1])/f'azdense{n}/user/sdmc/Vapecord' for n in 'ABCDUVYZ'}
    states = defaults(folders)
    for col, folder in enumerate(folders.values()):
        rows = read(folder/'Pa1751.bin', SIZE*2)
        for i, item in enumerate(ITEMS[col::8]):
            check(rows[i*SIZE:(i+1)*SIZE], item, states.get(item))
            print(f'{item:04X}', 'excluded wall' if item in WALL else 'three returns passed')
