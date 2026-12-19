"""Check private R2067–75 Save and Quit traces and two cold pickups per save."""
import csv
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_recovery import inventories
from check_layout import (check_buildings, check_town, decode,
                          pending_candidate, resident_key, supports)
from compare_eject import read
from compare_four_cell import xyz
from compare_two_cell_slides import TABLE, expected

TABLE_Z = struct.unpack('<I', struct.pack('<f', 960))[0]
EMPTY = 0x7ffe
KEY = 0x32c81091
PREFIX = f'Outdoor-{KEY:08X}'


def reservations(before, item):
    result = before.copy()
    pockets = bytearray(before['Player 1 pockets'])
    # The driver replaces pocket 12 before each Display.
    struct.pack_into('<I', pockets, 48, EMPTY)
    pockets[76] = 0
    result['Player 1 pockets'] = bytes(pockets)
    dresser = bytearray(before['Player 1 dresser'])
    if struct.unpack_from('<II', dresser, 158*4) != (EMPTY, EMPTY):
        raise ValueError('Occupied fixture reservations')
    struct.pack_into('<II', dresser, 158*4, item, TABLE)
    result['Player 1 dresser'] = bytes(dresser)
    return result


def saved(seed, post, item, x):
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    inv = inventories(data)
    if resident_key(data, 1) != KEY or inv != reservations(inventories(
            (seed/'garden_plus.dat').read_bytes()), item):
        raise ValueError('Unexpected owner or inventory change')
    slots = [f'{PREFIX}-{i}.bin' for i in range(2)]
    old = max(decode((seed/name).read_bytes(), KEY, i)[0] for i, name in enumerate(slots))
    previous = slots[old % 2]
    if (seed/previous).read_bytes() != (post/previous).read_bytes():
        raise ValueError('Previous generation changed')
    new = old + 1
    raw = (post/slots[new % 2]).read_bytes()
    generation, records = decode(raw, KEY, new % 2)
    links = supports(raw)
    if (generation != new or links != {158: 159} or set(records) != {158, 159} or
            records[159] != (TABLE, x, 29, 0, 0, 0) or records[158][:4] != (item, x, 29, 0)):
        raise ValueError('Unexpected table, upper item or attachment')
    pending = (post/f'{PREFIX}.pending').read_bytes()
    stamp = tuple(struct.unpack_from('<I', data, 0xa0+i)[0] for i in (0, 0x6b88))
    if pending[:1816] != raw or pending_candidate(
            pending, KEY, stamp, inv['Player 1 dresser'], old) != (new, records, links):
        raise ValueError('Recovery copy differs from native save or layout')
    return new, inv


def check_trace(rows, item, x, generation, phase):
    cold, pull = phase != 0, phase == 2
    rooms = [k for k, _ in groupby(row[2] for row in rows)]
    if rooms != [94, 99, 0] + ([] if cold else [96, 94]):
        raise ValueError(f'Unexpected room sequence {rooms}')
    play = [r for r in rows if r[3] != 0xffffffff]
    if len(play) < (790 if cold else 970) or any(
            r[0] != item or r[2] != 0 or r[3] != t for t, r in enumerate(play)):
        raise ValueError('Missing gameplay samples')
    if not cold:
        for t, pocket in ((0, TABLE), (137, TABLE), (138, EMPTY), (260, item),
                          (397, item), (398, EMPTY)):
            if play[t][5] != pocket:
                raise ValueError(f'Display pocket at {t}')
        if any(play[t][4] != key for t, key in ((750, 8), (858, 1), (958, 1))):
            raise ValueError('Missing save input')
    table, actor = play[520][9:11]
    link = play[520][15]
    if not table or not actor or actor == table or link >= 38:
        raise ValueError('Invalid restored actors')
    if cold:
        if (any(r[9] or r[10] for r in play[:3]) or play[3][9:11] != (table, 0) or
                play[4][9:11] != (table, actor) or xyz(play[4], 11) != (x*32+32, 136, 944)):
            raise ValueError('Unexpected restoration order or initial position')
    for t in range(5 if cold else 500, 790 if cold else 750):
        r = play[t]
        if r[7] != generation or r[9] != table or r[14] != TABLE_Z:
            raise ValueError(f'Table moved or generation changed at {t}')
        if cold and t >= 721:
            if r[10] or any(r[11:14]):
                raise ValueError(f'Upper actor survived pickup at {t}')
        else:
            near = (not cold and t < 597) or (pull and t >= 597)
            if (r[10] != actor or r[15] != link or
                    xyz(r, 11) != (x*32+32, 136, 976 if near else 944)):
                raise ValueError(f'Upper actor position or attachment at {t}')
        buttons, clip = 0, 12
        if (not cold or pull) and 540 <= t < 630:
            buttons, clip, _ = expected(t + (160 if pull else 0), True, True, True)
        if cold and t >= 710:
            buttons, clip, _ = expected(t+300, not pull, True, True)
        pocket = item if cold and t >= 714 else EMPTY
        if r[4:7] != (buttons, pocket, clip):
            raise ValueError(f'Input, pocket or clip at {t}: {r[4:7]}')


def compare(root):
    with (Path(__file__).resolve().parents[1]/'docs/tabletop-audit.csv').open(newline='') as src:
        items = [int(r['item'], 16) for r in csv.DictReader(src) if r['shape'] == '1']
    if len(items) != 20 or len(set(items)) != 20:
        raise ValueError('Unexpected two-cell catalogue')
    for batch in range(3):
        run = 2067 + batch*3
        for i, lab in enumerate('ABCDUVYZ'):
            item = items[(batch*8+i) % 20]
            x = 39 if lab == 'D' else 40
            seed = root/f'mount2006{lab}/pre'
            post = root/f'mount{run}{lab}/post'
            folder = root/f'azdense{lab}/user/sdmc/Vapecord'
            stage = run
            try:
                new, inventory = saved(seed, post, item, x)
                for phase in range(3):
                    stage = run + phase
                    check_trace(read(folder/f'Pa{stage}.bin', 3400), item, x, new-(phase == 0), phase)
                    if phase:
                        after = root/f'mount{stage}{lab}/post'
                        data = (after/'garden_plus.dat').read_bytes()
                        check_town(data)
                        check_buildings(data)
                        if (resident_key(data, 1) != KEY or
                                inventories(data) != inventory):
                            raise ValueError('Unsaved pickup changed stored inventory')
                        for name in (f'{PREFIX}-0.bin', f'{PREFIX}-1.bin',
                                     f'{PREFIX}.pending'):
                            if (post/name).read_bytes() != (after/name).read_bytes():
                                raise ValueError(f'Unsaved pickup changed {name}')
            except ValueError as exc:
                raise ValueError(f'R{stage} {lab} {item:04X}: {exc}') from exc
        print(f'R{run}–{run+2}: 8 saves, 8 far pickups, 8 pulls and near pickups')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
