"""Verify Save and Quit resident changes without restarting Azahar."""
import argparse
from pathlib import Path
import struct

from check_layout import check_buildings, check_town, decode, fingerprint, resident_key
from check_recovery import inventories
from compare_residents import layouts
from compare_turn_pickup import read


DIRECT = (2028, 2029, 2030)
FAILED = (2027, 2028, 2029, 2031, 2032)


def gameplay(rows, mayor, second, item, run):
    visits = 2 if run in DIRECT else 3
    for cycle in range(visits):
        phase = [r for r in rows if r[0] == cycle]
        select_mayor = (cycle == 1 and run in (2025, 2026, 2027, 2031)) or (cycle == 2 and run == 2025)
        key = mayor if select_mayor else second
        active = [r for r in phase if r[6]]
        if not phase or phase[0][2] != 94 or not active or any(r[6:8] != (key, key) for r in active):
            raise ValueError('Missing title screen or resident mismatch')
        if cycle == 1 and tuple(phase[0][7:9]) != (second, 1 if run in FAILED else 2):
            raise ValueError('Unexpected publication state at the first return to title')
        if any(r[15] for r in phase if r[2] == 94):
            raise ValueError('Stale active slots at title')
        if [r[4] for r in active[:600]] != list(range(1, 601)):
            raise ValueError('Missing gameplay samples')
        if cycle < visits-1:
            if (not any(r[2] == 96 for r in phase) or
                    [active[t-1][5] for t in (650, 758, 858)] != [8, 1, 1]):
                raise ValueError('Missing Save and Quit sequence')
        if cycle == 0:
            if active[349][5] != 2048 or active[319][8:14] != (1, 0x7ffe, 2, 2, 2, 0):
                raise ValueError('Missing initial seats or pickup')
        if key == mayor:
            expected = (12, 0x7ffe, 32, 17, 0, 9)
        else:
            unpublished = cycle == 0 or run == 2028 or (run == 2032 and cycle == 1)
            expected = (1 if unpublished else 2, item, 1, 1, 1, 0)
        for r in active[399:600]:
            if r[8:14] != expected or r[15].bit_count() != expected[3]:
                raise ValueError(f'Wrong layout or pocket in visit {cycle}, sample {r[4]}')


def compare(root, run, i):
    initial = root/f'mount2020{i}/post'
    lab = 'UVYZ'[i] if run == 2032 else str(i)
    final = root/f'mount{run}{lab}/post'
    before, after = ((p/'garden_plus.dat').read_bytes() for p in (initial, final))
    mayor, second = (resident_key(before, n) for n in (1, 2))
    check_buildings(after)
    check_town(after)
    advances = 3 if run in DIRECT else 5
    if int.from_bytes(after[:4], 'little') != int.from_bytes(before[:4], 'little')+advances:
        raise ValueError('Unexpected native startup or save count')
    for n, key in enumerate((mayor, second), 1):
        if resident_key(after, n) != key:
            raise ValueError('Resident identity changed')
    if layouts(initial, mayor) != layouts(final, mayor):
        raise ValueError('Unexpected mayor file change')
    old, current = layouts(initial, second), layouts(final, second)
    prefix = f'Outdoor-{second:08X}'
    prior, latest = prefix+'-1.bin', prefix+'-0.bin'
    # R2028 kept the pickup in memory but failed to repair slot zero.
    required = set(old) if run == 2028 else set(old) | {latest}
    if current[prior] != old[prior] or set(current) != required:
        raise ValueError('Wrong layout rotation')
    generation, records = decode(old[prior], second, 1)
    if generation != 1 or set(records) != {178, 179}:
        raise ValueError('Unexpected starting layout')
    item = records.pop(178)[0]
    journal = current[prefix+'.pending']
    if decode(journal[:1816], second, 0) != (2, records):
        raise ValueError('Unexpected staged pickup result')
    if (len(journal) != 1828 or (run != 2028 and journal[:1816] != current[latest]) or
            fingerprint(journal[:-4]) != int.from_bytes(journal[-4:], 'little')):
        raise ValueError('Unexpected second player journal')
    if run == 2028:
        stamp = tuple(struct.unpack_from('<I', after, 0xa0+0xa480+offset)[0]
                      for offset in (0, 0x6b88))
        if stamp == struct.unpack_from('<II', journal, 1816):
            raise ValueError('Expected a stale journal stamp after the original missed repair')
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
    folder = root/f'azdense{lab}/user/sdmc/Vapecord'
    gameplay(read(folder/f'Pa{run}.bin', 5000 if run in DIRECT else 8000), mayor, second, item, run)
    if run in FAILED and (folder/f'Missed{run}.bin').read_bytes() != struct.pack('<I', second):
        raise ValueError('Expected one failed second-resident write')
    if run == 2032 and (folder/'StageMiss2032.bin').read_bytes() != struct.pack('<I', second):
        raise ValueError('Expected one failed journal write')
    print(run, i, 'original missed repair reproduced' if run == 2028 else 'pickup verified', f'{item:04X}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    for run in range(2025, 2033):
        for profile in range(4):
            compare(args.root, run, profile)
