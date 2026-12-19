"""Cold boot, sound handles and inventory checks for wall appliance 2CD6."""
from pathlib import Path
from itertools import groupby
import struct
import sys

from check_cold_slides import EMPTY, KEY, PREFIX
from check_layout import check_buildings, check_town, decode, pending_candidate, resident_key, supports
from check_recovery import inventories

PANEL = 0x2f3c
APPLIANCE = 0x2cd6
LOOP = 0x10008be
ROW = struct.Struct('<32I')


def trace(root, lab, run):
    f = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(f.read_bytes()))
    if len(rows) != 4000 or any(row[1] != t for t, row in enumerate(rows)):
        raise ValueError('Missing input samples')
    rooms = [room for room, _ in groupby(rows, lambda r: r[2])]
    if rooms != ([94, 99, 0, 3] if lab == 'A' else [94, 99, 0, 96, 94]):
        raise ValueError(f'Unexpected rooms {rooms}')
    play = [row for row in rows if row[3] != 0xffffffff]
    if len(play) < 1200 or any(row[3] != t for t, row in enumerate(play)):
        raise ValueError('Incomplete trial')
    return play


def snapshot(root, lab, run, power):
    prior = root/(f'waseed{lab}' if run == 2103 else f'mount{run-1}{lab}/post')
    post = root/f'mount{run}{lab}/post'
    gen = 41+run-2103
    name = f'{PREFIX}-{1-gen%2}.bin'
    if (prior/name).read_bytes() != (post/name).read_bytes():
        raise ValueError('Prior slot changed')
    raw = (post/f'{PREFIX}-{gen%2}.bin').read_bytes()
    generation, records = decode(raw, KEY, gen%2)
    expected = {159: (PANEL, 40, 30, 0, 0, 0), 158: (APPLIANCE, 40, 30, 0, power, 0)}
    if (generation != gen or records != (expected if power else {}) or
            supports(raw) != ({158: 159} if power else {})):
        raise ValueError('Wrong saved power or parent')
    data = (post/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    current = inventories(data)
    journal = (post/f'{PREFIX}.pending').read_bytes()
    stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
    if (resident_key(data, 1) != KEY or journal[:1816] != raw or not pending_candidate(
            journal, KEY, stamp, current['Player 1 dresser'], gen-1)):
        raise ValueError('Invalid pending copy')

    inv = inventories((root/f'waseed{lab}/garden_plus.dat').read_bytes())
    if power:
        dresser = bytearray(inv['Player 1 dresser'])
        if struct.unpack_from('<II', dresser, 632) != (EMPTY, EMPTY):
            raise ValueError('Unavailable reservations')
        struct.pack_into('<II', dresser, 632, APPLIANCE, PANEL)
        inv['Player 1 dresser'] = bytes(dresser)
    else:
        pockets = bytearray(inv['Player 1 pockets'])
        struct.pack_into('<I', pockets, 48, APPLIANCE)
        struct.pack_into('<I', pockets, 0, PANEL)
        inv['Player 1 pockets'] = bytes(pockets)
    if current != inv:
        raise ValueError('Inventory mismatch')


def switch(rows, tap, initial):
    cue = 0x10008bd if initial == 3 else 0x10008bc
    for age in range(150):
        row = rows[tap+age]
        pose = initial if age < 10 else 3-initial if age < 91 else 4-initial
        if (not row[11] or row[12] != pose or row[4] != int(age < 4) or
                row[5] != (168 if 2 <= age < 34 else 12)):
            raise ValueError(f'Wall reach or pose at {tap+age}')
        handles = row[17:19]
        if ((LOOP in handles) != ((age <= 10) == (initial == 3)) or
                (age <= 10 and (cue in handles) != (age == 10))):
            raise ValueError(f'Unexpected switch or loop onset at {tap+age}')


def stable(rows, start, stop, pose):
    for t in range(start, stop):
        row = rows[t]
        if (not row[10] or not row[11] or row[14] >= 38 or row[12] != pose or
                row[23] != (pose+1)//2 or (LOOP in row[17:19]) != (pose == 3)):
            raise ValueError(f'Wrong mounted state or loop at {t}')


def pickup(rows, outdoor):
    for t in range(930, 1150 if outdoor else 1040):
        row = rows[t]
        clip = 169 if 962 <= t < 992 else 37 if 1082 <= t < 1108 else 12
        if row[5] != clip or row[21] != int(t >= 964):
            raise ValueError(f'Appliance pickup at {t}')
        if outdoor and row[22] != int(t >= 1081):
            raise ValueError(f'Partition pickup at {t}')


def compare(root):
    room = trace(root, 'A', 2103)
    switch(room, 560, 3)
    switch(room, 760, 1)
    pickup(room, False)
    for lab in 'BCD':
        first = trace(root, lab, 2103)
        taps = 'BCD'.index(lab)
        pose = 1 if taps == 1 else 3
        stable(first, 500, 560, 3)
        if taps:
            switch(first, 560, 3)
        if taps == 2:
            switch(first, 760, 1)
        stable(first, 900, 1200, pose)
        snapshot(root, lab, 2103, (pose+1)//2)
        second = trace(root, lab, 2104)
        stable(second, 250, 560, pose)
        switch(second, 560, pose)
        stable(second, 750, 1200, 4-pose)
        snapshot(root, lab, 2104, (5-pose)//2)
        final = trace(root, lab, 2105)
        stable(final, 250, 960, 4-pose)
        pickup(final, True)
        snapshot(root, lab, 2105, 0)
    print('2CD6 indoor reference, six outdoor taps, six cold loads and three pickup saves passed')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
