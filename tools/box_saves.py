"""Check private music box save snapshots and live inventory traces."""
import struct

from check_layout import fingerprint
from compare_eject import read
from service_saves import snapshot, snapshots

FIRST = 0x21e4


def cold_cycle(rows, item, step):
    initial = 0x2ca4 if item == FIRST else 0x2eca
    pause = (item == FIRST) == (step == 0)
    for t in range(240, 1560):
        row = rows[t]
        placed = (step == 0 and t >= 483) or step == 1 or (step == 2 and t < 741)
        pocket = initial if step == 0 and t < 330 else 0x7ffe if placed else item
        reservation = (1, 159, item) if placed else (0, 999, 0)
        if (row[0] != item or row[2] != pocket or tuple(row[8:11]) != reservation
                or row[6].bit_count() != 31 + placed):
            raise ValueError(f'Music box ownership at {t}')
        if placed:
            active = t >= 777 and step < 2
            paused = active and pause and t >= 986
            phase = (1 if t < 746 else 2 if t < 777 else 3 if not paused
                     else 4 if t < 1017 else 5)
            if (row[11] != phase or row[4] != (3 if paused else 2 if active else 0)
                    or bool(row[5]) != active or row[12] != (item-FIRST if active else 0xffffffff)
                    or row[13] != (209 if paused else t-777 if active else 0)):
                raise ValueError(f'Music box playback at {t}')
    if step < 3:
        if rows[1560][7] != 8 or rows[-1][15] != 1560:
            raise ValueError('Save request missing')
    elif any(r[15] or r[7] for r in rows):
        raise ValueError('Final reload must be passive')


def saves(root, u, v):
    for name, traces, item, index, x in (('U', u, FIRST, 1, 40), ('V', v, FIRST+90, 5, 43)):
        for run, initial, inv, outside in snapshots(root/name, item, index, x, 977, 23):
            expected = initial.copy()
            pockets = bytearray(initial['Player 1 pockets'])
            dresser = bytearray(initial['Player 1 dresser'])
            if struct.unpack_from('<I', dresser, 159*4)[0] != 0x7ffe:
                raise ValueError('Occupied shelf')
            struct.pack_into('<I', pockets, 48, 0x7ffe if outside else item)
            if outside:
                struct.pack_into('<I', dresser, 159*4, item)
            expected['Player 1 pockets'] = bytes(pockets)
            expected['Player 1 dresser'] = bytes(dresser)
            if expected != inv:
                raise ValueError(f'Changed inventory in {name} after R{run}')
            cold_cycle(read(traces/f'Pa{run}.bin', 1800), item, run-977)
    print('Both music boxes verified through three saves and a final cold boot')


def stack_rows(rows, item, step):
    paused = (step == 0) == (item == FIRST)
    for t in range(350, 1960):
        row = rows[t]
        table = (step == 0 and t >= 483) or step == 1 or (step == 2 and t < 1041)
        box = (step == 0 and t >= 843) or step == 1 or (step == 2 and t < 744)
        away = step == 1 and 600 <= t < 950
        if (row[0] != item or row[2] != (0x7ffe if box else item)
                or row[3] != (0x7ffe if table else 0x29e4)
                or tuple(row[8:11]) != ((1, 158, item) if box else (0, 999, 0))):
            raise ValueError(f'Tabletop ownership at {t}')
        if away:
            if t == 750 and (row[6] or row[11] != 999):
                raise ValueError('Tabletop did not stream out')
            continue
        if row[6].bit_count() != 30 + table + box:
            raise ValueError(f'Wrong actor count at {t}')
        if box:
            active = t >= 1077 and step < 2
            closed = active and paused and t >= 1286
            lid = (1 if t < 1046 else 2 if t < 1077 else 3 if not closed
                   else 4 if t < 1317 else 5)
            if (row[11] != lid or row[4] != (3 if closed else 2 if active else 0)
                    or bool(row[5]) != active or row[12] != (item-FIRST if active else 0xffffffff)
                    or row[13] != (209 if closed else t-1077 if active else 0)):
                raise ValueError(f'Tabletop playback at {t}')
    if step < 3:
        if rows[1960][7] != 8 or rows[-1][15] != 1960:
            raise ValueError('Tabletop save request missing')
    elif any(r[15] or r[7] for r in rows):
        raise ValueError('Tabletop final reload must be passive')


def stack_saves(root, traces, item, first, removed, child):
    key = fingerprint((root/'980'/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    previous, initial, base, journal = snapshot(root/'980', key, 25, 31)
    fallback = base
    cleared = bytearray(base[12:-4])
    spare, = struct.unpack_from('<I', cleared, removed*10)
    cleared[removed*10:removed*10+10] = bytes(10)
    placed = cleared.copy()
    struct.pack_into('<I6B', placed, 10, 0x29e4, 40, 27, 0, 13, 159, 112)
    struct.pack_into('<I6B', placed, child*10, item, 41 | 128, 27, 0, 12, 158, 2)
    for step in range(4):
        run = first+step
        folder = root/str(run)
        outside = step < 2
        garden, inv, raw, pending = snapshot(folder, key, 26 if outside else 27, 32 if outside else 30)
        if step == 2:
            fallback = journal[:1816]
        if (folder/f'Outdoor-{key:08X}-{fallback[8] & 1}.bin').read_bytes() != fallback:
            raise ValueError(f'Overwritten tabletop fallback at {run}')
        if raw[12:-4] != (placed if outside else cleared):
            raise ValueError(f'Incorrect parent, placement or reservation at {run}')
        if step < 3 and garden == previous:
            raise ValueError('Missing native tabletop save')
        if step in (0, 2):
            if pending[1816:1824] != garden[0xa0:0xa4] + garden[0x6c28:0x6c2c]:
                raise ValueError('Wrong tabletop save stamp')
        elif pending != journal:
            raise ValueError('Unnecessary tabletop layout write')
        expected = initial.copy()
        pockets = bytearray(initial['Player 1 pockets'])
        dresser = bytearray(initial['Player 1 dresser'])
        struct.pack_into('<III', pockets, 48, 0x7ffe if outside else item,
                         0x7ffe if outside else 0x29e4, spare)
        struct.pack_into('<I', dresser, removed*4, 0x7ffe)
        if outside:
            struct.pack_into('<II', dresser, 158*4, item, 0x29e4)
        expected['Player 1 pockets'] = bytes(pockets)
        expected['Player 1 dresser'] = bytes(dresser)
        if inv != expected:
            raise ValueError(f'Unexpected inventory after tabletop save {run}')
        stack_rows(read(traces/f'Pa{run}.bin', 2200), item, step)
        previous, journal = garden, pending
