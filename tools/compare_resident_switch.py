"""Verify Save and Quit resident changes without restarting Azahar."""
import argparse
from pathlib import Path
import struct

from check_layout import check_buildings, check_town, decode, fingerprint, resident_key
from check_recovery import inventories
from compare_residents import layouts
from compare_turn_pickup import read


def gameplay(rows, mayor, second, item, run):
    for cycle in range(3):
        phase = [r for r in rows if r[0] == cycle]
        key = mayor if cycle == 1 or (cycle == 2 and run == 2025) else second
        active = [r for r in phase if r[6]]
        if not phase or phase[0][2] != 94 or not active or any(r[6:8] != (key, key) for r in active):
            raise ValueError('Missing title screen or resident mismatch')
        if cycle == 1 and tuple(phase[0][7:9]) != (second, 1 if run == 2027 else 2):
            raise ValueError('Unexpected publication state at the first return to title')
        if any(r[15] for r in phase if r[2] == 94):
            raise ValueError('Stale active slots at title')
        if [r[4] for r in active[:600]] != list(range(1, 601)):
            raise ValueError('Missing gameplay samples')
        if cycle < 2:
            if (not any(r[2] == 96 for r in phase) or
                    [active[t-1][5] for t in (650, 758, 858)] != [8, 1, 1]):
                raise ValueError('Missing Save and Quit sequence')
        if cycle == 0:
            if active[349][5] != 2048 or active[319][8:14] != (1, 0x7ffe, 2, 2, 2, 0):
                raise ValueError('Missing initial seats or pickup')
        if key == mayor:
            expected = (12, 0x7ffe, 32, 17, 0, 9)
        else:
            expected = (1 if cycle == 0 else 2, item, 1, 1, 1, 0)
        for r in active[399:600]:
            if r[8:14] != expected or r[15].bit_count() != expected[3]:
                raise ValueError(f'Wrong layout or pocket in visit {cycle}, sample {r[4]}')


def compare(root, run, i):
    initial = root/f'mount2020{i}/post'
    final = root/f'mount{run}{i}/post'
    before, after = ((p/'garden_plus.dat').read_bytes() for p in (initial, final))
    mayor, second = (resident_key(before, n) for n in (1, 2))
    check_buildings(after)
    check_town(after)
    if int.from_bytes(after[:4], 'little') != int.from_bytes(before[:4], 'little')+5:
        raise ValueError('Expected three startups and two saves')
    for n, key in enumerate((mayor, second), 1):
        if resident_key(after, n) != key:
            raise ValueError('Resident identity changed')
    if layouts(initial, mayor) != layouts(final, mayor):
        raise ValueError('Unexpected mayor file change')
    old, current = layouts(initial, second), layouts(final, second)
    prefix = f'Outdoor-{second:08X}'
    prior, latest = prefix+'-1.bin', prefix+'-0.bin'
    if current[prior] != old[prior] or set(current) != set(old) | {latest}:
        raise ValueError('Wrong layout rotation')
    generation, records = decode(old[prior], second, 1)
    if generation != 1 or set(records) != {178, 179}:
        raise ValueError('Unexpected starting layout')
    item = records.pop(178)[0]
    if decode(current[latest], second, 0) != (2, records):
        raise ValueError('Unexpected pickup result')
    journal = current[prefix+'.pending']
    if (len(journal) != 1828 or journal[:1816] != current[latest] or
            fingerprint(journal[:-4]) != int.from_bytes(journal[-4:], 'little')):
        raise ValueError('Unexpected second player journal')
    bag = inventories(before)
    for region, slot, original, value in (('pockets', 12, 0x7ffe, item), ('dresser', 178, item, 0x7ffe)):
        name = 'Player 2 '+region
        data = bytearray(bag[name])
        if struct.unpack_from('<I', data, slot*4)[0] != original:
            raise ValueError('Unexpected starting inventory')
        struct.pack_into('<I', data, slot*4, value)
        bag[name] = bytes(data)
    if inventories(after) != bag:
        raise ValueError('Another pocket or dresser changed')
    folder = root/f'azdense{i}/user/sdmc/Vapecord'
    gameplay(read(folder/f'Pa{run}.bin', 8000), mayor, second, item, run)
    if run == 2027 and (folder/'Missed2027.bin').read_bytes() != struct.pack('<I', second):
        raise ValueError('Expected one failed second-resident write')
    print(run, i, 'verified resident changes and pickup', f'{item:04X}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    for run in (2025, 2026, 2027):
        for profile in range(4):
            compare(args.root, run, profile)
