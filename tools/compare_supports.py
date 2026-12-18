"""Check paired private Azahar traces for every EUR WA support."""
import argparse
from pathlib import Path

import catalog
from compare_drag import value
from compare_eject import read

LAMP = 0x2D02
SPAN = 940


def placement(rows, item, height, x, z):
    base, lamp, slot = rows[540][10], rows[540][9], rows[540][11]
    if not lamp or not base or lamp == base or slot >= 48:
        raise ValueError(f'{item:04X} missing support or attachment')
    for t, r in enumerate(rows):
        pocket = (item if t < 138 or t >= 841 else LAMP if
                  260 <= t < 398 or 714 <= t < 800 else 0x7ffe)
        live = 398 <= t < 721
        state = 999 if not live else 0 if t < 444 else 1 if t == 444 else 2 if t < 714 else 6
        if (r[0] != item or r[2] != pocket or r[9] != (lamp if live else 0)
                or r[10] != (base if 138 <= t < 848 else 0)
                or r[11] != (slot if live else 999) or r[12] != state):
            raise ValueError(f'{item:04X} actor or pocket at {t}')
        if 520 <= t < 714 and (value(r[7]) != x or value(r[8]) != z
                                or abs(value(r[13])-value(r[6])-height) > .001):
            raise ValueError(f'{item:04X} misplaced oil lamp at {t}')


def supports(data, indoor, profiles):
    ids = [int(r[0], 16) for r in catalog.checklist(data, catalog.audit(data))
           if r[6] == 'support candidate']
    if len(ids) != 194:
        raise ValueError('Unexpected catalog')
    for run in range(1115, 1120):
        for col, pair in enumerate(('UY', 'VZ')):
            logs = [read(profiles[n]/f'Pa{run}.bin', 20*SPAN) for n in pair]
            for trial in range(20):
                item = ids[((run-1115)*40+trial*2+col) % len(ids)]
                height = indoor[5*(item-0x2000)+3]
                room, town = (log[trial*SPAN:(trial+1)*SPAN] for log in logs)
                placement(room, item, height, 240, 368)
                placement(town, item, height, 1296, 976)
                for t, (a, b) in enumerate(zip(room, town)):
                    if a[14:] != b[14:] or (t >= 520 and a[4:6] != b[4:6]):
                        raise ValueError(f'{item:04X} scale, input, clip or power at {t}')
        print(f'R{run} passed 40 support pairs')


# Alternating A/C and B/D. The last 20 trials extend the pilot to all
# storage and stereo supports and include more ordinary switch controls.
TARGETS = (
    0x29eb, 0x2c3e, 0x2f56, 0x2c3f, 0x2c44, 0x2c0a, 0x2a6a, 0x2d44,
    0x29f0, 0x29e8, 0x2a4b, 0x2ee3, 0x2a0c, 0x2a17, 0x2a22, 0x2a38,
    0x2a43, 0x2a4e, 0x2a64, 0x2a7a, 0x2a85, 0x2aea, 0x2ba0, 0x2dce,
    0x2dde, 0x2e05, 0x2f58, 0x3094, 0x2efd, 0x2fa8, 0x2f53, 0x2f66
)
INTERVAL = 1240


def check_tap(room, town, item, storage, stereo, blocked):
    for rows in (room, town):
        if (rows[540][0] != item or not rows[540][9] or not rows[540][10]
                or rows[540][11] >= 48 or rows[540][5] != 1 or rows[542][4] != 159
                or any(r[15] != 1 for r in rows[540:545])):
            raise ValueError(f'{item:04X} missing attachment or tap')
        if (rows[600][5] != int(storage or stereo or blocked)
                or (storage and rows[600][14] != 3)
                or (stereo and rows[600][3] != 15) or rows[965][3] != 6):
            raise ValueError(f'{item:04X} incorrect response or return to idle')
        if (rows[1004][2] != LAMP or rows[1011][9] or not rows[1011][10]
                or rows[1141][2] != item or rows[-1][9:11] != (0, 0)):
            raise ValueError(f'{item:04X} pickup order')
    for t in range(520, INTERVAL):
        a, b = room[t], town[t]
        if (a[4:6] != b[4:6] or a[14:] != b[14:] or a[2] != b[2]
                or (stereo and (a[3] == 15) != (b[3] == 15))):
            raise ValueError(f'{item:04X} clip, state, input or pocket at {t}')


def tapping(data, indoor, profiles):
    menus = {int(r[0], 16) for r in catalog.checklist(data, catalog.audit(data))
             if r[6] == 'support candidate' and r[3] in (23, 24, 39)}
    if len(menus) != 20 or not menus.issubset(TARGETS):
        raise ValueError('Missing menu support')
    for run in (1122, 1123):
        for col, pair in enumerate(('AC', 'BD')):
            logs = [read(profiles[n]/f'Pa{run}.bin', 16*INTERVAL) for n in pair]
            for trial, item in enumerate(TARGETS[col::2]):
                start = trial*INTERVAL
                room, town = (log[start:start+INTERVAL] for log in logs)
                front = run == 1122 or item == 0x29f0
                blocked = not front and item in menus and not indoor[(item-0x2000)*5+4] & 8
                check_tap(room, town, item, front and item in menus and item != 0x2a4b,
                          front and item == 0x2a4b, blocked)
        print(f'R{run} passed 32 target pairs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('param', type=Path)
    parser.add_argument('profiles', nargs=4, type=Path, help='U V Y Z trace directories')
    parser.add_argument('--targets', nargs=4, type=Path, help='A B C D trace directories')
    args = parser.parse_args()
    profiles = dict(zip('UVYZ', args.profiles))
    data = (args.param/'Item.bin').read_bytes()
    indoor = (args.param/'ItemIndoor.bin').read_bytes()
    supports(data, indoor, profiles)
    if args.targets:
        tapping(data, indoor, dict(zip('ABCD', args.targets)))


if __name__ == '__main__':
    main()
