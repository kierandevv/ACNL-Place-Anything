"""Verify nearest light and independent saved switches in nine-piece groups."""
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_cold_slides import KEY, PREFIX
from check_floor_poses import ROW
from check_layout import check_buildings, check_town, decode, pending_candidate, resident_key
from check_recovery import inventories

ITEMS = tuple(int(value, 16) for value in """
29E6 2A06 2A14 2A1C 2A28 2A40 2A56 2A61 2A69 2A77 2A80
2A8D 2A98 2AA3 2AAE 2AB9 2AC4 2ACF 2ADA 2AE5 2AED 2B9E
2C17 2C7D 2C7E 2C7F 2CC2 2CC7 2D08 2D09 2D0B 2D16 2D20
2D63 2D86 2D8E 2DB5 2DBE 2DCA 2DD3 2DE2 2DE9 2DF9 2E01
2E06 2E17 2E39 2E83 2E8C 2E91 2EA3 2EA4 2EA5 2EA6 2EA7
2EA8 2EA9 2EAA 2EAB 2EAC 2EB4 2EB8 2EBF 2FAA 2FD6 300D
""".split())
SITES = [(39+i%3*3, (25, 29, 32)[i//3]) for i in range(9)]


def floats(words):
    return struct.unpack(f'<{len(words)}f', struct.pack(f'<{len(words)}I', *words))


def nearest(lit, player, actual):
    x, z = player
    distances = {(sx*32+16, 136, sz*32+16): (sx*32+16-x)**2+(sz*32+16-z)**2
                 for sx, sz in lit}
    return (actual in distances and distances[actual] < 256**2 and
            distances[actual] == min(distances.values()))


def check_play(play, column, step, interrupted=False):
    fade = 0
    for t, row in enumerate(play[:1650]):
        if row[3] != t or row[7] != 40+step:
            raise ValueError(f'Unexpected sample or generation at {t}')
        age = (t-320)%140 if 320 <= t < 1580 else 140
        if t >= 250 and (row[4] != int(age < 5) or row[5] != (159 if 2 <= age < 8 and not (interrupted and 880 <= t < 1300) else 12)):
            raise ValueError(f'Unexpected input or clip at {t}')
        if interrupted and 881 <= t < 1174 and row[6] != 15:
            raise ValueError('Missing action 15 interruption')
        lit = []
        for j, site in enumerate(SITES):
            k = 8+j*5
            item = ITEMS[(column+8*j) % len(ITEMS)]
            ignored = interrupted and 4 <= j <= 6
            on = (column+j+step+int(t >= 326+140*j and not ignored))%2
            if t >= 250 and row[k:k+5] != (item, on, on, on+1, 0):
                raise ValueError(f'{item:04X} state at {t}: {row[k:k+5]}')
            if on and item != 0x2a14:
                lit.append(site)
        strength, *xyz = floats(row[54:58])
        if row[53]:
            fade = min(100, fade+10)
            if strength != fade or tuple(xyz) not in [(x*32+16, 136, z*32+16) for x, z in lit]:
                raise ValueError(f'Incorrect fade or dark source at {t}')
        elif fade or t > 20:
            raise ValueError(f'Point light lost at {t}')
        if t >= 250 and not nearest(lit, floats(play[t-1][58:60]), tuple(xyz)):
            raise ValueError(f'Wrong nearest light at {t}')


def check_start(play, records, stride, baseline):
    wrong = 0
    for j, (item, _, _, _, power, _) in records.items():
        if not power:
            continue
        b = 8+stride*j
        first = next((t for t, r in enumerate(play[:25]) if r[b]), None)
        if first is None:
            raise ValueError(f'Missing light {item:04X}')
        on = power-1
        flag = 1 if baseline else on
        wrong += int(flag != on)
        if play[first][b:b+5] != (item, 0, flag, power, 120):
            raise ValueError(f'First light flag {item:04X} at {first}')
        for t in range(first+1, 250):
            if play[t][b:b+5] != (item, on, on, power, 0):
                raise ValueError(f'Light state {item:04X} at {t}')
    return wrong


def compare(root, start=2107):
    baseline = start == 2107
    wrong = 0
    for column, lab in enumerate('ABCDUVYZ'):
        prior = root/f'litSeed{lab}'
        inv = inventories((prior/'garden_plus.dat').read_bytes())
        for run in range(start, start+3+int(baseline and column == 0)):
            step = min(run-start, 2)
            interrupted = run == 2109 and column == 0
            f = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = list(ROW.iter_unpack(f.read_bytes()))
            play = [r for r in rows if r[3] != 0xffffffff]
            if (len(rows) != 4400 or len(play) < 1912 or any(t != r[1] for t, r in enumerate(rows)) or
                    [k for k, _ in groupby(rows, lambda r: r[2])] != [94, 99, 0, 96, 94]):
                raise ValueError(f'Incomplete boot R{run} {lab}')
            try:
                records = decode((prior/f'{PREFIX}-{step%2}.bin').read_bytes(), KEY, step%2)[1]
                wrong += check_start(play, records, 5, baseline)
                check_play(play, column, step, interrupted)
            except ValueError as exc:
                raise ValueError(f'R{run} {lab}: {exc}') from exc
            post = root/f'mount{run}{lab}/post'
            data = (post/'garden_plus.dat').read_bytes()
            check_buildings(data)
            check_town(data)
            if inventories(data) != inv or resident_key(data, 1) != KEY:
                raise ValueError('Inventory or resident changed')
            for delta in (0, 1):
                gen = step+40+delta
                name = f'{PREFIX}-{gen%2}.bin'
                raw = (post/name).read_bytes()
                generation, records = decode(raw, KEY, gen%2)
                expected = {i: (ITEMS[(column+i*8)%len(ITEMS)], x, z, 0,
                                1+(column+i+step+(0 if interrupted and 4 <= i <= 6 else delta))%2, 0) for i, (x, z) in enumerate(SITES)}
                if generation != gen or records != expected or (not delta and raw != (prior/name).read_bytes()):
                    raise ValueError(f'Layout R{run} {lab} generation {gen}')
            stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
            journal = (post/f'{PREFIX}.pending').read_bytes()
            if raw != journal[:1816] or not pending_candidate(journal, KEY, stamp, inv['Player 1 dresser'], gen-1):
                raise ValueError('Missing matching recovery copy')
            if not interrupted:
                prior = post
    print(f'R{start}: {wrong} initial flag mismatches, 66 models, 216 switches, 24 clean saves')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
    compare(Path(sys.argv[1]), 2126)
