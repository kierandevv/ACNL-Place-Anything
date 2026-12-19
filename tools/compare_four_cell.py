"""Check paired four-cell tabletop placements, attachment and Y pickups in Azahar."""
import csv
from pathlib import Path
import struct
import sys

from compare_eject import read

ROCK = 0x2e71
SPAN = 940


def phase(t, start, pickup):
    if t < start or t >= pickup+7:
        return 999
    if t >= pickup:
        return 6
    return 0 if t < start+46 else 1 if t == start+46 else 2


def verify(rows, base, centre, height, *, early=False):
    if len(rows) != SPAN:
        raise ValueError('Incomplete tabletop trial')
    floor, upper = rows[600][7:9]
    if not floor or not upper or floor == upper:
        raise ValueError(f'{base:04X} missing actor')
    x, y, z = centre
    buttons = {start+j: key for start, key in ((15, 1024), (120, 1), (210, 2),
               (275, 1024), (380, 1), (470, 2), (710, 2048), (840, 2048)) for j in range(4)}
    for t, row in enumerate(rows):
        pocket = (base if t < 138 or t >= 841 else ROCK if
                  260 <= t < 398 or 714 <= t < 800 else 0x7ffe)
        if row[0] != base or row[2:4] != (pocket, buttons.get(t, 0)):
            raise ValueError(f'{base:04X} item, transfer or input at {t}')
        if t >= 520 and row[4] != (166 if 712 <= t < 742 else 37 if 842 <= t < 868 else 12):
            raise ValueError(f'{base:04X} pickup clip at {t}')
        for j, (ptr, start, pickup) in enumerate(((floor, 138, 841), (upper, 398, 714))):
            state = phase(t, start, pickup)
            if early and state == 6:  # R2048 town recorded only active slots.
                state = 999
            if row[5+j] != state or row[7+j] != (ptr if state != 999 else 0):
                raise ValueError(f'{base:04X} actor {j} lifetime at {t}')
            if state != 999:
                k = 9+3*j
                xyz = struct.unpack('<3f', struct.pack('<3I', *row[k:k+3]))
                if xyz != (x, y+j*height, z):
                    raise ValueError(f'{base:04X} actor {j} position {xyz} at {t}')


def compare(root):
    with (root/'catalog.csv').open(newline='') as src:
        bases = [int(r['item_hex'], 16) for r in csv.DictReader(src)
                 if r['shape'] == '2' and r['tabletop'] == 'support candidate']
    if len(bases) != 35 or len(set(bases)) != 35:
        raise ValueError('Unexpected four-cell support catalog')
    heights = set()
    for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
        room, first, town = [read(root/f'azdense{n}/user/sdmc/Vapecord/Pa{run}.bin', 9*SPAN)
                             for n, run in ((inside, 2048), (outside, 2048), (outside, 2049))]
        x = 1280 if outside == 'D' else 1312
        for trial in range(9):
            start = trial*SPAN
            item = bases[(4*trial+col) % 35]
            a, b, c = (log[start:start+SPAN] for log in (room, first, town))
            height, = struct.unpack('<f', struct.pack('<I', a[600][13]))
            if not 16 <= height <= 30:
                raise ValueError('Unexpected indoor height')
            heights.add(height)
            verify(a, item, (256, 0, 352), height)
            verify(b, item, (x, 112, 960), height, early=True)
            if item == 0x2e84:
                # The driver continued with the rock after Display refused the base.
                if (any(r[7] or r[5] != 999 for r in c) or
                        any(r[2] != item for r in c[:260]) or
                        any(r[2] != ROCK for r in c[711:800]) or
                        any(r[4] != 37 for r in c[712:738]) or
                        any(r[6] != phase(t, 398, 711) for t, r in enumerate(c))):
                    raise ValueError('Unexpected floor control after refused support')
                for lab in 'BDVZ':
                    retry = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa2050.bin', SPAN)
                    verify(retry, item, (1280 if lab == 'D' else 1312, 112, 960), height)
                    if any(r[15] != ref[15] for r, ref in zip(retry, a)):
                        raise ValueError(f'2E84 yaw mismatch in {lab}')
                c = None
            else:
                verify(c, item, (x, 112, 960), height)
            for t, (ref, original) in enumerate(zip(a, b)):
                mirrored = (-ref[15]) % 65536 if outside == 'D' else ref[15]
                if original[15] != mirrored or (c is not None and c[t][15] != ref[15]):
                    raise ValueError(f'{item:04X} yaw mismatch at {t}')
    print('35 supports plus a repeat, heights', sorted(heights))


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
