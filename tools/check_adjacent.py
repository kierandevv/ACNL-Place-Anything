"""Read-only checks for adjacent rotated tables and pending recovery on EUR WA."""
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_layout import (check_buildings, check_town, decode, pending_candidate,
                          resident_key, supports)
from check_recovery import inventories
from check_cold_slides import EMPTY, KEY, PREFIX

ITEMS = (0x29f0, 0x29f0, 0x2bf4, 0x2d56, 0x2b22, 0x2b7b)
ALL = set(range(6))
BLOCKED = {0, 2, 3}
ROW = struct.Struct('<64I')


def model(n, k):
    if k < 2:
        return ITEMS[k], (n+k)%4, 1312+k*64, 112, 960
    near = n%2 != (k-2)//2
    return ITEMS[k], (n+k)%4, 1296+(k-2)*32, 136, 976 if near else 944


def actors(row, n, active, *, native=False):
    if row[60] != len(active):
        raise ValueError('Wrong actor count')
    found = {}
    for i in range(row[60]):
        raw = struct.pack('<6I', *row[24+i*6:30+i*6])
        item, yaw, x, y, z, link = struct.unpack('<II3fI', raw)
        k = int(x > 1312) if item == ITEMS[0] else ITEMS.index(item)
        if (k in found or k not in active or yaw % 16384 or
                model(n, k) != (item, yaw//16384, x, y, z)):
            raise ValueError(f'Misplaced or duplicate actor {k}')
        found[k] = (link >> 16, link & 65535)
    for k, (_, parent) in found.items():
        # In C a native actor precedes the plugin pool. R2097/98
        # record actual engine slots instead of trace indices.
        if k >= 2 and parent != found[(k-2)//2][0] + int(n == 2 and not native):
            raise ValueError('Wrong parent actor')


def trace(root, lab, run):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [k for k, _ in groupby(rows, lambda r: r[2])]
    if (len(rows) != (4200 if run == 2095 else 3600) or rooms != [94, 99, 0, 96, 94] or
            any(row[1] != t for t, row in enumerate(rows))):
        raise ValueError('Incomplete Save and Quit trace')
    return [r for r in rows if r[3] != 0xffffffff]


def pickups(play, n, first, *, native=False):
    blocked = BLOCKED if n == 3 else set()
    active = ALL - blocked
    taken = set()
    if first:
        order = (3, 4) if n%2 else (4, 3)
    else:
        order = (2, 5, 0, 1)
        taken = {3, 4} - blocked
        active -= taken
    for t in range(300, 880):
        row = play[t]
        clip, buttons = 12, 0
        for i, k in enumerate(order):
            age = t-360-i*120
            if 0 <= age < 4:
                buttons = 2048
            if k in blocked:
                continue
            if 2 <= age < (28 if k < 2 else 32):
                clip = 37 if k < 2 else 166 if model(n, k)[4] == 976 else 167
            if age == (1 if k < 2 else 4):
                active.remove(k)
                taken.add(k)
        if (row[3:6] != (t, buttons, clip) or row[7] != (40 if first else 41) or
                row[8:24] != tuple(ITEMS[k] if k in taken else EMPTY for k in range(16))):
            raise ValueError(f'Unexpected pickup at {t}')
        actors(row, n, active, native=native)
    return ALL-taken


def saved(seed, post, remaining, generation, *, flower=False):
    data = (post/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    before = inventories((seed/'garden_plus.dat').read_bytes())
    current = inventories(data)
    for key, slots in (('Player 1 pockets', ALL-remaining), ('Player 1 dresser', remaining)):
        expected = bytearray(before[key])
        for k, item in enumerate(ITEMS):
            struct.pack_into('<I', expected, k*4, item if k in slots else EMPTY)
        if flower and key == 'Player 1 pockets':
            struct.pack_into('<I', expected, 0, 0xd293e)
            if 0 in slots:
                struct.pack_into('<I', expected, 24, ITEMS[0])
        before[key] = expected
    if before != current or resident_key(data, 1) != KEY:
        raise ValueError('Unexpected pocket, dresser or identity change')
    raw = (post/f'{PREFIX}-{generation%2}.bin').read_bytes()
    gen, records = decode(raw, KEY, generation%2)
    original = (seed/f'{PREFIX}-0.bin').read_bytes()
    _, all_records = decode(original, KEY, 0)
    if (gen != generation or records != {k: all_records[k] for k in remaining} or
            supports(raw) != {k: (k-2)//2 for k in remaining if k >= 2}):
        raise ValueError('Wrong saved attachment or placement')
    if flower and generation == 42:
        # Picking up the flower changes only the native save.
        return
    pending = (post/f'{PREFIX}.pending').read_bytes()
    stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
    if pending[:1816] != raw or not pending_candidate(
            pending, KEY, stamp, current['Player 1 dresser'], generation-1):
        raise ValueError('Missing recovery copy')


def compare(root):
    for n, lab in enumerate('ABCDUVYZ'):
        seed = root/f'adjseed{lab}'
        first = root/f'mount2092{lab}/post'
        damaged = root/f'adjbad{lab}'
        clean = root/f'mount2093{lab}/post'
        recovered = root/f'mount2094{lab}/post'
        slot = f'{PREFIX}-1.bin'
        for name in ('garden_plus.dat', f'{PREFIX}-0.bin', f'{PREFIX}.pending', slot):
            raw = bytearray((first/name).read_bytes())
            if name == slot:
                raw[-1] ^= 1
            if raw != (damaged/name).read_bytes():
                raise ValueError('Incorrect damaged fixture')
        for run, post in ((2092, first), (2093, clean), (2094, recovered)):
            try:
                remaining = pickups(trace(root, lab, run), n, run == 2092)
                saved(seed, post, remaining, 41 if run == 2092 else 42)
                prior = seed if run == 2092 else first
                name = f'{PREFIX}-0.bin' if run == 2092 else slot
                if (post/name).read_bytes() != (prior/name).read_bytes():
                    raise ValueError('Previous generation missing or unrepaired')
            except ValueError as exc:
                raise ValueError(f'R{run} {lab}: {exc}') from exc
    print('24 adjacent-table saves including eight checksum recoveries')

    for run in (2097, 2098):
        remaining = pickups(trace(root, 'C', run), 2, run == 2097, native=True)
        saved(root/'adjseedC', root/f'mount{run}C/post', remaining, 41 if run == 2097 else 42)
    for lab in 'DZ':
        cleared = trace(root, lab, 2095)
        picked = trace(root, lab, 2096)
        for t in (300, 400):
            actors(cleared[t], 3, set())
        if cleared[372][4] != 2048 or cleared[400][8] != 0xd293e:
            raise ValueError('Flower pickup missing')
        if [r[60] for r in cleared[480:484]] != [0, 1, 2, 3]:
            raise ValueError("Unexpected restoration sequence")
        for t in (484, 850, 1250, 1450):
            actors(cleared[t], 3, BLOCKED)
        actors(cleared[1000], 3, set() if lab == 'Z' else BLOCKED)
        for t in range(300, 850):
            live = {k for k, end in ((2, 364), (3, 484), (0, 601)) if t < end}
            row = picked[t]
            actors(row, 3, live)
            pockets = [0xd293e, ITEMS[1], EMPTY, EMPTY, ITEMS[4], ITEMS[5]]+[EMPTY]*10
            for k in BLOCKED-live:
                pockets[k or 6] = ITEMS[k]
            clip = 166 if 362 <= t < 392 or 482 <= t < 512 else 37 if 602 <= t < 628 else 12
            if row[5] != clip or tuple(pockets) != row[8:24]:
                raise ValueError(f'Occupied pocket recovery at {t}')
        for run in (2095, 2096):
            post = root/f'mount{run}{lab}/post'
            saved(root/'adjseedD', post, BLOCKED if run == 2095 else set(),
                  42 if run == 2095 else 43, flower=True)
            if (post/f'{PREFIX}-0.bin').read_bytes() != (root/f'mount2093D/post/{PREFIX}-0.bin').read_bytes():
                raise ValueError('Blocked placements changed')
    print('Native slot repeat and both flower recovery paths passed')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
