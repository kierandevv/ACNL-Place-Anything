"""Validate private two-resident Azahar saves and interrupted layout publication."""
from pathlib import Path
import struct
import sys

from check_layout import check_buildings, check_town, decode, pending_candidate, resident_key
from check_recovery import inventories
from compare_adjacent_seats import check, movement
from compare_turn_pickup import read


def layouts(folder, key):
    return {p.name: p.read_bytes() for p in folder.glob(f'Outdoor-{key:08X}*')}


def check_save(root, i, run, seed, expected_bag, expected, mayor_files):
    folder = root/f'mount{run}{i}/post'
    data = (folder/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    if inventories(data) != expected_bag:
        raise ValueError(f'Inventory mismatch for R{run} profile {i}')
    if int.from_bytes(data[:4], 'little')-int.from_bytes(seed[:4], 'little') != (2 if run == 2020 else 3):
        raise ValueError('Wrong native save counter')
    mayor, other = (resident_key(data, n) for n in (1, 2))
    if (mayor, other) != (resident_key(seed, 1), resident_key(seed, 2)):
        raise ValueError('Resident identities changed')
    if layouts(folder, mayor) != mayor_files:
        raise ValueError('Mayor layout changed')
    files = layouts(folder, other)
    slot = f'Outdoor-{other:08X}-1.bin'
    recovery = f'Outdoor-{other:08X}.pending'
    if run == 2020:
        if set(files) != {slot, recovery} or decode(files[slot], other, 1) != (1, expected):
            raise ValueError('Wrong player two layout')
        stamp = tuple(struct.unpack_from('<I', data, 0xa0+0xa480+o)[0] for o in (0, 0x6b88))
        if pending_candidate(files[recovery], other, stamp, expected_bag['Player 2 dresser'], 0) != (1, expected, {}):
            raise ValueError('Wrong player two journal')
    else:
        published = layouts(root/f'mount2020{i}/post', other)
        if run == 2024:
            del published[slot]  # The mayor must not publish another player's journal.
        if files != published:
            raise ValueError(f'Wrong restored files for R{run} profile {i}')


def compare(root):
    seed = (root/'second2019/garden_plus.dat').read_bytes()
    mayor, other = (resident_key(seed, n) for n in (1, 2))
    original = layouts(root/'mount19830/post', mayor)
    if len(original) != 3 or mayor == other:
        raise ValueError('Missing distinct resident controls')
    for i, lab in enumerate('BDVZ'):
        folder = root/f'azdense{lab}/user/sdmc/Vapecord'
        if int.from_bytes((folder/'Key2019.bin').read_bytes(), 'little') != other:
            raise ValueError('Wrong active resident')
        town = read(folder/'Pa2019.bin', 1400)
        room = read(root/f'azdense{"ACUY"[i]}/user/sdmc/Vapecord/Pa2006.bin', 1400)
        check(town, i, True)
        error = movement(room[520:1160], town[520:1160])
        centre, side = (0x29ef, 0x2a6a) if i < 2 else (0x2a6a, 0x29ef)
        expected = {178: (centre, 40, 30, 0, 0, 0), 179: (side, 41 if i % 2 else 39, 30, 0, 0, 0)}
        bag = inventories(seed)
        storage = bytearray(bag['Player 2 dresser'])
        if struct.unpack_from('<II', storage, 178*4) != (0x7ffe, 0x7ffe):
            raise ValueError('Occupied test slots')
        struct.pack_into('<II', storage, 178*4, centre, side)
        bag['Player 2 dresser'] = bytes(storage)
        for run in range(2020, 2025):
            check_save(root, i, run, seed, bag, expected, original)
            rows = read(root/f'azdense{i}/user/sdmc/Vapecord/Pa{run}.bin', 1200)
            player_two = run in (2020, 2021, 2023)
            if any(r[0] != (other if player_two else mayor) for r in rows):
                raise ValueError('Unexpected resident during play')
            if run == 2020:
                if [rows[t][3] for t in (960, 1068, 1168)] != [8, 1, 1]:
                    raise ValueError('Missing save request')
                if any(r[2] != 0x7ffe or r[5:7] != (2, 2) for r in rows[520:960]):
                    raise ValueError('Missing active seats before saving')
                continue
            if any(r[3] != (2 if player_two else 32) or r[2] != 0x7ffe for r in rows):
                raise ValueError('Wrong layout size or pocket')
            if rows[740][10]:
                raise ValueError('Incomplete unload')
            for t in (320, 1150):
                r = rows[t]
                if player_two:
                    if r[5:8] != (2, 2, 1) or not all(r[8:10]) or r[10].bit_count() != 2:
                        raise ValueError('Missing player two seats')
                elif any(r[8:10]) or r[7] != 12 or r[10].bit_count() != 17:
                    raise ValueError('Unexpected mayor actors')
        print(i, 'resident separation and recovery passed, peak position error', error)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
