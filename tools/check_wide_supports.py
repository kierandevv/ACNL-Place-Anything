"""R2151–53 paired two-cell TV placement, interaction and pickup controls."""
import csv
from pathlib import Path
import struct
import sys

from check_cold_slides import EMPTY, KEY
from check_layout import check_buildings, check_town, resident_key
from check_recovery import inventories

TV = 0x2d31
ROW = struct.Struct('<32I')
MENUS = (23, 24, 39)


def candidates(root):
    with (root/'catalog.csv').open(newline='') as src:
        models = {int(r['item_hex'], 16): (int(r['class']), int(r['shape']))
                  for r in csv.DictReader(src) if r['tabletop'] == 'support candidate'
                  and r['shape'] in ('1', '2')}
    ids = sorted(models, key=lambda i: (models[i][0] in MENUS, i))
    if len(models) != 115 or sum(shape == 1 for _, shape in models.values()) != 80:
        raise ValueError('Unexpected two-cell support catalog')
    return models, ids+[0x29f0, 0x2a4b, 0x29eb, 0x2c44, 0x2efd]


def xyz(row, start):
    return struct.unpack('<3f', struct.pack('<3I', *row[start:start+3]))


def phase(age, removal):
    if age < 0 or age >= removal+7:
        return None
    if age >= removal:
        return 6
    return 0 if age < 46 else 1 if age == 46 else 2


def held(t, span):
    if t < 520:
        u = t%260
        if 15 <= u < 19:
            return 1024
        if 120 <= u < 124:
            return 1
        if 210 <= u < 214:
            return 2
    if 540 <= t < 545:
        return 1
    if span == 1240 and 696 <= t <= 940 and (t-696)%24 < 4:
        return 2
    if span-240 <= t < span-235 or span-100 <= t < span-95:
        return 2048
    return 0


def check(rows, item, kind, shape, outside):
    span = len(rows)
    x, y, z = (1296, 112, 976) if outside else (240, 0, 368)
    height = rows[520][29]
    base, upper = rows[520][10], rows[520][18]
    if not base or not upper or base == upper or not height:
        raise ValueError('Missing support, TV or height')
    take = span-236
    lift = span-99
    for t, r in enumerate(rows):
        if r[4] != held(t, span) or r[9] != item:
            raise ValueError(f'Input or item at {t}')
        lower = phase(t-138, lift-138)
        child = phase(t-398, take-398)
        if (r[10] != (base if lower is not None else 0) or r[14] != (lower or 0)
                or r[18] != (upper if child is not None else 0) or r[22] != (child or 0)):
            raise ValueError(f'Actor or phase at {t}')
        if 520 <= t < take:
            if (not r[11] or r[20] != r[11] or r[11] == r[19] or
                    xyz(r, 23) != (x+16, y+height, z) or r[29] != height):
                raise ValueError(f'Attachment or TV height at {t}')
            if r[21] != int(t >= 546 and kind not in MENUS):
                raise ValueError(f'TV switch at {t}')
        if 520 <= t < lift:
            offset = 16 if shape == 2 else 0
            if xyz(r, 15) != (x+offset, y, z-offset):
                raise ValueError(f'Support position at {t}')
        for word, inserting, displaying, returning, clear in (
                (30, 0, 138, lift, span-20), (31, 260, 398, take, span-150)):
            mask = r[word]
            if mask.bit_count() != int(inserting <= t < displaying or returning <= t < clear):
                raise ValueError(f'Pocket transfer {word} at {t}')
    if kind == 23 and rows[600][13] != 3:
        raise ValueError('Drawer failed to open')
    if kind == 39 and rows[600][6] != 15:
        raise ValueError('Music menu failed to open')
    return height


def capture(root, lab, run):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    trials = 1 if run in (2157, 2158, 2159) else 10
    span = 1240 if run in (2152, 2157, 2158, 2159) else 940
    col = 'ABCDUVYZ'.index(lab)
    if (len(rows) != (3700 if trials == 1 else 15400 if span == 1240 else 12400) or
            any(r[0] != col or r[1] != i for i, r in enumerate(rows)) or
            len(play) < 260+trials*span or
            any(r[3] != t or r[2] != (3 if col < 4 else 0) for t, r in enumerate(play))):
        raise ValueError(f'Incomplete boot R{run} {lab}')
    return [play[start:start+span] for start in range(260, 260+trials*span, span)]


def check_files(root, lab, run, inv):
    folder = root/f'mount{run}{lab}/post'
    data = (folder/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    if inventories(data) != inv or resident_key(data, 1) != KEY:
        raise ValueError('Unexpected inventory or owner change')
    for p in (root/'waseedA').glob('Outdoor-*.bin'):
        if p.read_bytes() != (folder/p.name).read_bytes():
            raise ValueError('Unexpected layout change')


def pair(room, town, item, kind, shape):
    height = check(room, item, kind, shape, False)
    if height != check(town, item, kind, shape, True):
        raise ValueError('Height changed')
    for t in range(520, len(room)):
        a, b = room[t], town[t]
        if a[5] != b[5] or a[21] != b[21] or (kind == 23 and a[13] != b[13]):
            raise ValueError(f'Clip or state at {t}, {a[5], a[21], a[13]} vs {b[5], b[21], b[13]}')
    return height


def cold_pickups(root):
    from check_table_power import check_play, check_save, layout, ROW as WIDE
    for n, lab in enumerate('ABCDUVYZ'):
        prior = root/f'mount2136{lab}/post'
        inv = inventories((prior/'garden_plus.dat').read_bytes())
        before = layout(n, 1)
        for run in (2155, 2156):
            post = root/f'mount{run}{lab}/post'
            path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = list(WIDE.iter_unpack(path.read_bytes()))
            play = [r for r in rows if r[3] != 0xffffffff]
            cycle = run-2153
            if (len(rows) != 4400 or len(play) < 1912 or rows[-1][2] != 94 or
                    any(r[0] != n or r[1] != t for t, r in enumerate(rows)) or
                    any(r[2] != 0 or r[3] != t or r[7] != cycle+40 for t, r in enumerate(play[:1650]))):
                raise ValueError(f'Incomplete save R{run} {lab}')
            if run == 2155:
                after, _, _ = check_play(play, before, run, lab, first_free=True)
                destinations = {j: j-4 for j in range(4, 12)}
            else:
                after = {}
                destinations = {j: 8+j for j in range(4)}
                for t, r in enumerate(play[250:1650], 250):
                    age = (t-320)%150 if 320 <= t < 920 else 150
                    taken = sum(t >= 321+150*j for j in range(4))
                    if (r[60] != (1 << (8+taken))-1 or any(r[8:56]) or
                            r[4] != 2048*int(age < 5) or r[5] != (37 if 2 <= age < 28 else 12) or
                            any((r[56+j] & 65535) != (0 if j < taken else 0x29f0) for j in range(4))):
                        raise ValueError(f'Table pickup R{run} {lab} at {t}')
            check_save(prior, post, cycle, before, after, inv, pocket_slots=destinations)
            prior, before = post, after
    print('64 tabletop and 32 support pickups, 16 native saves')



def spaces(trial):
    if trial < 16:
        return (65535 << trial) & 65535
    if trial < 32:
        return 1 << (trial-16)
    return (0x8081, 0x1402, 0x2468, 0xc000, 0xefff, 0xaaaa, 0x5555, 0x9020)[trial-32]


def check_pickup(rows, holes):
    first = holes & -holes
    for t in range(620, 940):
        r = rows[t]
        base = first if 841 <= t < 920 else 0
        tv = first if 704 <= t < 790 else 0
        if (r[30], r[31]) != (base, tv) or r[8] != ((holes ^ (base|tv)) << 16 | (65535 ^ holes)):
            raise ValueError(f'Pocket selection or existing item at {t}')


def compare(root):
    models, ids = candidates(root)
    inv = inventories((root/'waseedA/garden_plus.dat').read_bytes())
    seen, heights = set(), set()
    for run in (2151, 2152, 2153, 2154, 2157):
        for col, (a, b) in enumerate(zip('ABCD', 'UVYZ')):
            room, town = (capture(root, lab, run) for lab in (a, b))
            for lab in (a, b):
                check_files(root, lab, run, inv)
            for j, (inside, outside) in enumerate(zip(room, town)):
                trial = j*4+col
                item = ids[(run-2150)%3*40+trial]
                if run == 2157:
                    item = (0x2e05, 0x2a4b, 0x29eb, 0x29f0)[col]
                if run == 2152 and item == 0x2e05:
                    if (inside[234][5:7] != (28, 42) or inside[398][8] != TV or
                            any(r[18] for r in inside)):
                        raise ValueError('Missing indoor interruption')
                    check(outside, item, *models[item], True)
                    continue
                try:
                    heights.add(pair(inside, outside, item, *models[item]))
                    if run == 2157:
                        seen.add(item)
                        for t, word in ((1004, 31), (1141, 30)):
                            if inside[t][word] != 1 or outside[t][word] != 1:
                                raise ValueError('Expected first pocket on retry')
                    elif run == 2154:
                        for rows in (inside, outside):
                            check_pickup(rows, spaces(trial))
                    else:
                        seen.add(item)
                        for word, t in ((30, len(inside)-99), (31, len(inside)-236)):
                            if inside[t][word] != 2 or outside[t][word] != 1 << 12:
                                raise ValueError('Expected historical pocket mismatch')
                except ValueError as exc:
                    raise ValueError(f'R{run} {a}/{b} {item:04X}: {exc}') from exc
    if seen != set(models):
        raise ValueError('Missing support')
    print(len(seen), 'models,', len(heights), 'heights, 40 paired inventory patterns')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
    cold_pickups(Path(sys.argv[1]))
