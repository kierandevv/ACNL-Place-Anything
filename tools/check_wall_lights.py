"""Mixed wall/floor switch and pickup verification in private EUR WA saves."""
from pathlib import Path
from itertools import groupby
import struct
import sys

from check_cold_slides import KEY, PREFIX, EMPTY
from check_floor_poses import ROW
from check_group_lights import check_start, floats
from check_layout import (check_buildings, check_town, decode, pending_candidate,
                          resident_key, supports)
from check_recovery import inventories

LIGHTS = (0x2a0a, 0x2a81, 0x2aa4, 0x2aaf, 0x2ad9, 0x2afc, 0x2b9f, 0x2cd5,
          0x2d0a, 0x2d77, 0x2d7b, 0x2dd9, 0x2e2e, 0x2eb9, 0x2fca, 0x2fcb)


def layout(n, cycle):
    turns = (3, 1) if n%2 else (0, 2)
    result = {}
    for i, item in enumerate((0x2fe3, 0x2fe3, 0x2a28, *LIGHTS[n*2:n*2+2])):
        k = i if i < 3 else i-3
        power = 0 if i < 2 else 1+(n+i+cycle)%2
        result[i] = (item, (40, 44, 42)[k], 29, (*turns, 0)[k], power, 0)
    return result


def pivot(record):
    _, x, z, turn, _, _ = record
    dx, dz = ((0, 3), (3, 0), (0, -3), (-3, 0))[turn]
    if x == 42:
        return 1360, 136, 944
    return x*32+16+dx, 148, z*32+16+dz


def check_play(rows, n, cycle):
    records = layout(n, cycle)
    strength = 100
    for t in range(250, 1250):
        row = rows[t]
        age = (t-310)%200 if 310 <= t < (1250 if cycle == 2 else 910) else 200
        buttons = (2048 if cycle == 2 else 1) if age < 4 else 0
        if row[3] != t or row[4] != buttons or row[7] != 40+cycle:
            raise ValueError(f'Input or layout generation at {t}')
        clip = 12
        lit = []
        for k, when in ((3, 320), (4, 520), (2, 715)):
            base = 8+9*k
            item = records[k][0]
            on = (n+k+cycle+int(cycle != 2 and t >= when))%2
            if cycle == 2 and row[61] & (1 << k):
                continue
            if cycle != 2 and ((k != 2 and when-8 <= t < when+24) or
                               (k == 2 and 712 <= t < 717)):
                clip = 159 if k == 2 else 168
            if row[base:base+5] != (item, on, on, on+1, 0):
                raise ValueError(f'Power {item:04X} at {t}')
            x, y, z = pivot(records[k])
            if (row[base+5], row[base+7]) != (100*x, 100*z):
                raise ValueError(f'Pivot {item:04X} at {t}')
            if on:
                lit.append((x, y, z))
        if cycle != 2:
            if row[5] != clip or row[61]:
                raise ValueError(f'Reach or inventory at {t}')
            px, pz = floats(rows[t-1][58:60])
            def distance(p):
                return (p[0]-px)**2+(p[2]-pz)**2
            strength = min(100, strength+10) if lit else max(0, strength-10)
            fade, *source = floats(row[54:58])
            if (row[53] != int(bool(lit)) or fade != strength or
                    (lit and (tuple(source) not in lit or distance(source) != min(map(distance, lit))))):
                raise ValueError(f'Wrong source or fade at {t}')
        else:
            mask = 0
            for j, k in enumerate((3, 4, 2, 0, 1)):
                elapsed = t - (310 + 200*j)
                high = k >= 3 and records[k][0] != 0x2fcb
                if 2 <= elapsed < (32 if k >= 3 else 28):
                    clip = (169 if high else 170) if k >= 3 else 37
                gone = elapsed >= (4 if high else 1)
                if gone:
                    mask |= 1 << k
                if row[8+9*k] != (0 if gone else records[k][0]):
                    raise ValueError(f'Actor {k} at {t}')
            if row[61] != mask or row[5] != clip or row[53] != int(bool(lit)):
                raise ValueError(f'Pickup at {t}')


def compare(root, start=2111):
    wrong = 0
    for n, lab in enumerate('ABCDUVYZ'):
        prior = root/f'beam{lab}'
        inv = inventories((prior/'garden_plus.dat').read_bytes())
        for cycle, run in enumerate(range(start, start+3)):
            f = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = list(ROW.iter_unpack(f.read_bytes()))
            play = [r for r in rows if r[3] != 0xffffffff]
            if (len(rows) != 4000 or len(play) < 1512 or any(t != r[1] for t, r in enumerate(rows)) or
                    any(t != r[3] for t, r in enumerate(play)) or
                    [k for k, _ in groupby(rows, lambda r: r[2])] != [94, 99, 0, 96, 94]):
                raise ValueError(f'Incomplete boot R{run} {lab}')
            try:
                wrong += check_start(play, layout(n, cycle), 9, start == 2111)
                check_play(play, n, cycle)
            except ValueError as exc:
                raise ValueError(f'R{run} {lab}: {exc}') from exc
            post = root/f'mount{run}{lab}/post'
            data = (post/'garden_plus.dat').read_bytes()
            check_buildings(data)
            check_town(data)
            if cycle == 2:
                items = [r[0] for r in layout(n, cycle).values()]
                inv['Player 1 pockets'] = struct.pack('<5I', *items) + inv['Player 1 pockets'][20:]
                inv['Player 1 dresser'] = struct.pack('<5I', *([EMPTY]*5)) + inv['Player 1 dresser'][20:]
            if inventories(data) != inv or resident_key(data, 1) != KEY:
                raise ValueError(f'Inventory or resident R{run} {lab}')
            for delta in (0, 1):
                gen = cycle+40+delta
                name = f'{PREFIX}-{gen%2}.bin'
                raw = (post/name).read_bytes()
                generation, records = decode(raw, KEY, gen%2)
                expected = layout(n, cycle+delta) if gen < 43 else {}
                if (generation != gen or records != expected or
                        supports(raw) != ({3: 0, 4: 1} if expected else {}) or
                        (not delta and raw != (prior/name).read_bytes())):
                    raise ValueError(f'Layout R{run} {lab} generation {gen}')
            stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
            journal = (post/f'{PREFIX}.pending').read_bytes()
            if raw != journal[:1816] or not pending_candidate(journal, KEY, stamp, inv['Player 1 dresser'], gen-1):
                raise ValueError('Missing matching recovery copy')
            prior = post
    print(f'R{start}: {wrong} initial flag mismatches, 16 wall models, 48 switches, 40 pickups and 24 cold sessions')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
    compare(Path(sys.argv[1]), 2129)
