"""Check four tables with eight separately powered items per EUR WA save."""
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_cold_slides import EMPTY, KEY, PREFIX
from check_floor_poses import ROW
from check_layout import (check_buildings, check_town, decode, pending_candidate,
                          resident_key, supports)
from check_recovery import inventories

ITEMS = tuple(int(x, 16) for x in """
29E6 2A40 2AAE 2ADA 2B3C 2B69 2B7F 2B83
2C17 2C2A 2C74 2C75 2C7C 2C7D 2C7E 2C7F
2C83 2C88 2CA0 2CC7 2D02 2D06 2D0B 2D16
2D20 2D2B 2D38 2D45 2D54 2D56 2D68 2D8E
2D9E 2DE2 2E08 2E2F 2E5F 2E61 2E6E 2E79
2E91 2EA2 2EA3 2EA4 2EA5 2EA6 2EA7 2EA8
2EA9 2EAA 2EAB 2EAC 2EDF 2F28 2FDF 3080
3081 3086 3087 309C 30B4 2C2A 2F28 2D56
""".split())
MOTORS = {0x2b3c, 0x2c2a, 0x309c}
FRONT = {0x2c2a, 0x2ea2, 0x2e08}


def layout(n, turned):
    records = {i: (0x29f0, 40+2*(i%2), 25+4*(i//2), (n+i+2*turned)%4, 0, 0) for i in range(4)}
    for k, item in enumerate(ITEMS[n::8]):
        turn = 0 if turned and item in FRONT else (n+k+2*turned)%4
        records[4+k] = (item, 40+k%4, 26+4*(k//4), turn, 1+(n+k+turned)%2, 0)
    return records


def actor(row, k):
    b = 8+6*k
    return struct.unpack('<HBBBBH3fHH', struct.pack('<6I', *row[b:b+6]))


def contact(row):
    x, z = struct.unpack('<ff', struct.pack('<II', *row[61:63]))
    col = int(x//32)-40
    if row[63] != 32768 or z not in (879, 1007) or not 0 <= col < 4:
        raise ValueError(f'Unexpected contact {x} {z}')
    return col + 4*int(z == 1007)


def check_play(play, records, run, lab, *, first_free=False):
    pickup = (run-2132)%3 == 2
    current = records.copy()
    first = {}
    coast = {}
    mask = accepted = refused = 0
    blocked = run == 2133 and lab == 'U'
    for t, row in enumerate(play[:1650]):
        age = (t-320)%150 if 320 <= t < 1520 else 150
        clip = (166 if pickup else 159) if 2 <= age < (32 if pickup else 8) else 12
        if row[4] != (2048 if pickup else 1)*int(age < 5) or (t >= 300 and row[5] != clip):
            raise ValueError(f'Unexpected input or clip at {t}')
        if age == (4 if pickup else 6):
            k = contact(play[t-age])
            intended = (t-320)//150
            if k != (5 if run == 2133 and lab == 'A' and intended == 4 else intended):
                raise ValueError(f'Unexpected target at {t}')
            item, x, z, turn, power, song = current[k+4]
            if pickup:
                del current[k+4]
                mask |= 1 << (k if first_free else k+4)
            elif item in FRONT and turn:
                refused += 1
            else:
                accepted += 1
                current[k+4] = (item, x, z, turn, 3-power, song)
                if item in MOTORS and power == 2:
                    coast[k] = t+10
        if row[60] != mask:
            raise ValueError(f'Wrong pocket mask at {t}')
        slots = set()
        for j, word in enumerate(row[56:60]):
            if blocked and j == 3 and t < 281:
                if word or (2 <= t < 280 and not 992 <= struct.unpack('<f', struct.pack('<I', row[62]))[0] < 1007):
                    raise ValueError('Expected player clearance delay')
                continue
            if not word and t < 25:
                continue
            if word & 65535 != 0x29f0 or word >> 16 >= 38:
                raise ValueError(f'Missing table {j} at {t}')
            slots.add(word >> 16)
        if t >= 25 and len(slots) != 4-int(blocked and t < 281):
            raise ValueError(f'Duplicate table slot at {t}')
        for k in range(8):
            actual = actor(row, k)
            if k+4 not in current:
                if any(actual):
                    raise ValueError(f'Actor remained after pickup at {t}')
                continue
            item, x, z, turn, power, _ = current[k+4]
            delayed = blocked and k >= 6
            if delayed and t < 282+k-6 and any(actual):
                raise ValueError(f'Child arrived before delayed support at {t}')
            if not actual[0] and k not in first and t < (282+k-6 if delayed else 25):
                continue
            created = first.setdefault(k, t) == t
            on = power-1
            state = 2 if t < coast.get(k, 0) else on
            parent = 65535 if created else row[56+k//2] >> 16
            expected = (item, 0 if created else state, on, power, 120 if created else 0,
                        turn*16384, x*32+16, 136, z*32+16, parent)
            slot = actual[-1] & 255
            if actual[:-1] != expected or slot >= 38 or slot in slots:
                raise ValueError(f'Actor {k} at {t}, expected {expected}, got {actual}')
            if t == 250 and run >= 2134 and bool(actual[-1] & 0x800) != (item in FRONT):
                raise ValueError(f'Wrong side rule for {item:04X}')
            slots.add(slot)
    return current, accepted, refused


def check_save(prior, post, cycle, before, after, inv, *, pocket_slots=None):
    data = (post/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    if cycle == 2 or pocket_slots is not None:
        for name in ('pockets', 'dresser'):
            key = 'Player 1 '+name
            buf = bytearray(inv[key])
            for j in before.keys() - after.keys():
                slot = pocket_slots[j] if name == 'pockets' and pocket_slots is not None else j
                if name == 'pockets' and struct.unpack_from('<I', buf, 4*slot)[0] != EMPTY:
                    raise ValueError('Occupied pickup destination')
                struct.pack_into('<I', buf, 4*slot, before[j][0] if name == 'pockets' else EMPTY)
            inv[key] = bytes(buf)
    if inventories(data) != inv or resident_key(data, 1) != KEY:
        raise ValueError('Unexpected resident or inventory')
    for delta, records in enumerate((before, after)):
        gen = 40+cycle+delta
        name = f'{PREFIX}-{gen%2}.bin'
        raw = (post/name).read_bytes()
        # Both routes use four 2x2 tables. Derive the support from the
        # expected cell so sparse and wide upper layouts work as well.
        links = {}
        for j, record in records.items():
            if j >= 4:
                x, z = record[1:3]
                parents = [i for i in range(4) if 0 <= x-records[i][1] < 2
                           and 0 <= z-records[i][2] < 2]
                if len(parents) != 1:
                    raise ValueError('Expected one table under each child')
                links[j] = parents[0]
        if (decode(raw, KEY, gen%2) != (gen, records) or supports(raw) != links or
                (not delta and raw != (prior/name).read_bytes())):
            raise ValueError(f'Layout mismatch generation {gen}')
    stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
    journal = (post/f'{PREFIX}.pending').read_bytes()
    if raw != journal[:1816] or pending_candidate(
            journal, KEY, stamp, inv['Player 1 dresser'], gen-1) != (gen, records, links):
        raise ValueError('Recovery copy mismatch')


def compare(root):
    accepted = refused = pickups = 0
    for turned, seed in enumerate(('tablePower', 'tableTurn')):
        for n, lab in enumerate('ABCDUVYZ'):
            prior = root/f'{seed}{lab}'
            inv = inventories((prior/'garden_plus.dat').read_bytes())
            records = layout(n, turned)
            for cycle in range(3):
                run = 2132+3*turned+cycle
                path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
                rows = list(ROW.iter_unpack(path.read_bytes()))
                play = [r for r in rows if r[3] != 0xffffffff]
                if (len(rows) != 4400 or len(play) < 1912 or
                        any(t != r[1] or r[0] != n for t, r in enumerate(rows)) or
                        any(t != r[3] or r[7] != cycle+40 for t, r in enumerate(play[:1650])) or
                        [k for k, _ in groupby(rows, lambda r: r[2])] != [94, 99, 0, 96, 94]):
                    raise ValueError(f'Incomplete boot R{run} {lab}')
                post = root/f'mount{run}{lab}/post'
                try:
                    after, ok, no = check_play(play, records, run, lab)
                    check_save(prior, post, cycle, records, after, inv)
                except ValueError as exc:
                    raise ValueError(f'R{run} {lab}: {exc}') from exc
                accepted += ok
                refused += no
                pickups += len(records)-len(after)
                prior, records = post, after
    print(f'{len(set(ITEMS))} models, {accepted} switches, {refused} rear refusals, {pickups} pickups')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
