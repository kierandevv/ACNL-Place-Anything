"""Verify resident changes, interrupted saves and cold starts in Azahar."""
import argparse
from pathlib import Path
import struct

from check_layout import check_buildings, check_town, decode, fingerprint, pending_candidate, resident_key
from check_recovery import inventories
from compare_residents import layouts
from compare_turn_pickup import read


DIRECT = (2028, 2029, 2030)
DOUBLE_FAILURE = (2032, 2034, 2035, 2036)
UNCHANGED = (2034, 2036)  # Old build and deliberately mismatched retries.
FAILED = (2027, 2028, 2029, 2031) + DOUBLE_FAILURE


def gameplay(rows, mayor, second, item, run):
    visits = 2 if run in DIRECT else 3
    for cycle in range(visits):
        phase = [r for r in rows if r[0] == cycle]
        select_mayor = ((cycle == 1 and run not in DIRECT and run != 2032) or
                        (cycle == 2 and run == 2025))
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
            unpublished = (cycle == 0 or run in (2028, *UNCHANGED) or
                           (run == 2032 and cycle == 1))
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
    required = set(old) if run in (2028, *UNCHANGED) else set(old) | {latest}
    if current[prior] != old[prior] or set(current) != required:
        raise ValueError('Wrong layout rotation')
    generation, records = decode(old[prior], second, 1)
    if generation != 1 or set(records) != {178, 179}:
        raise ValueError('Unexpected starting layout')
    item = records.pop(178)[0]
    journal = current[prefix+'.pending']
    if run in UNCHANGED:
        if current != old:
            raise ValueError('Unexpected retry or changed prior layout')
    elif decode(journal[:1816], second, 0) != (2, records):
        raise ValueError('Unexpected staged pickup result')
    if (len(journal) != 1828 or (latest in current and journal[:1816] != current[latest]) or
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
    if run in DOUBLE_FAILURE and (folder/f'StageMiss{run}.bin').read_bytes() != struct.pack('<I', second):
        raise ValueError('Expected one failed journal write')
    if run == 2036 and (folder/'Guard2036.bin').read_bytes() != struct.pack('<I', 1 if i < 2 else 2):
        raise ValueError('Expected changed stamp or changed layout')
    status = {2028: 'original missed repair', 2034: 'original lost retry', 2036: 'retry rejected'}
    print(run, i, status.get(run, 'pickup verified'), f'{item:04X}')


def cold_reload(root, i, run):
    initial = root/f'mount2035{i}/post'
    lab = str(i) if run == 2040 else 'UVYZ'[i]
    final = root/f'mount{run}{lab}/post'
    before, after = ((p/'garden_plus.dat').read_bytes() for p in (initial, final))
    check_buildings(after)
    check_town(after)
    if int.from_bytes(after[:4], 'little') != int.from_bytes(before[:4], 'little')+1:
        raise ValueError('Expected one cold start')
    bag = inventories(before)
    if inventories(after) != bag:
        raise ValueError('Inventory changed after cold start')
    for player in (1, 2):
        key = resident_key(before, player)
        if resident_key(after, player) != key or layouts(initial, key) != layouts(final, key):
            raise ValueError('Resident or layout changed during cold start')
    second = resident_key(before, 2)
    pockets = struct.unpack_from('<16I', bag['Player 2 pockets'])
    item = pockets[12]
    if 0x7ffe in pockets:
        raise ValueError('Expected full pockets after first pickup')
    rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', 2400 if run == 2037 else 3200)
    active = [r for r in rows if r[6]]
    required = 940 if run == 2037 else 1500
    if (rows[0][2] != 94 or len(active) < required or
            [r[4] for r in active] != list(range(1, len(active)+1))):
        raise ValueError('Missing cold reload samples')
    for r in active[399:1149]:
        if r[5:14] != (0, second, second, 2, item, 1, 1, 1, 0) or r[15].bit_count() != 1:
            raise ValueError('Wrong seat or pocket after cold start')
    if run in (2039, 2040):
        if [(r[4], r[5]) for r in active if r[5]] != [(t, 2048) for t in range(1150, 1154)]:
            raise ValueError('Expected one Y pickup')
    if run == 2039:
        for r in active[1150:]:
            if r[6:15] != (second, second, 2, item, 1, 1, 1, 0, 41) or r[15].bit_count() != 1:
                raise ValueError('Expected full-pocket dialogue and intact seat')
    if run == 2040:
        seat = struct.unpack_from('<I', bag['Player 2 dresser'], 179*4)[0]
        snapshot = root/f'azdense{lab}/user/sdmc/Vapecord/Seat2040.bin'
        if list(struct.iter_unpack('<5I', snapshot.read_bytes())) != [
                (t, item, 0x7ffe if t <= 1150 else seat, pockets[13], seat if t <= 1150 else 0x7ffe)
                for t in (1070, 1150, 1300, 1500)]:
            raise ValueError('Wrong seat transfer after freeing a pocket')
        for r in active[1299:]:
            if r[6:14] != (second, second, 2, item, 0, 0, 0, 0) or r[15]:
                raise ValueError('Remaining seat did not clear after pickup')
    print(run, i, 'cold reload verified', f'{item:04X}')


def last_pickup(root, i):
    initial, saved, loaded = (root/f'mount{run}{i}/post' for run in (2035, 2041, 2042))
    start = loaded.parent/'start'
    before, after, cold = ((p/'garden_plus.dat').read_bytes() for p in (initial, saved, loaded))
    mayor, second = (resident_key(before, n) for n in (1, 2))
    bag = inventories(before)
    pockets = bytearray(bag['Player 2 pockets'])
    dresser = bytearray(bag['Player 2 dresser'])
    first, displaced = struct.unpack_from('<II', pockets, 12*4)
    empty, seat = struct.unpack_from('<II', dresser, 178*4)
    if {first, seat} != {0x29ef, 0x2a6a} or (empty, displaced) != (0x7ffe, 0x3057):
        raise ValueError('Unexpected last pickup fixture')
    struct.pack_into('<I', pockets, 13*4, seat)
    struct.pack_into('<II', dresser, 178*4, displaced, empty)
    bag.update({'Player 2 pockets': bytes(pockets), 'Player 2 dresser': bytes(dresser)})
    for data, advances in ((after, 2), (cold, 3)):
        check_buildings(data)
        check_town(data)
        if (int.from_bytes(data[:4], 'little') != int.from_bytes(before[:4], 'little')+advances or
                (resident_key(data, 1), resident_key(data, 2)) != (mayor, second) or inventories(data) != bag):
            raise ValueError('Unexpected save counter, resident or inventory after final pickup')
    if any(layouts(path, mayor) != layouts(initial, mayor) for path in (saved, start, loaded)):
        raise ValueError('Mayor layout changed during last pickup')
    prior, latest, pending = (f'Outdoor-{second:08X}'+suffix for suffix in ('-0.bin', '-1.bin', '.pending'))
    files = layouts(saved, second)
    stamp = tuple(struct.unpack_from('<I', after, 0xa0+0xa480+o)[0] for o in (0, 0x6b88))
    if (set(files) != {prior, latest, pending} or files[prior] != layouts(initial, second)[prior] or
            files[latest] != files[pending][:1816] or
            pending_candidate(files[pending], second, stamp, dresser, 2) != (3, {}, {})):
        raise ValueError('Missing committed empty layout')
    if i == 3:
        del files[prior]
    fixture = files.copy()
    if i in (1, 3):
        del fixture[latest]
    if i == 2:
        fixture[latest] = fixture[latest][:113]
    if layouts(start, second) != fixture or layouts(loaded, second) != files:
        raise ValueError('Wrong recovery fixture or repair')
    folder = root/f'azdense{i}/user/sdmc/Vapecord'
    rows = read(folder/'Pa2041.bin', 4200)
    active = [r for r in rows if r[6]]
    if (rows[-1][0:3] != (1, 4199, 94) or rows[-1][7:9] != (second, 3) or
            [r[4] for r in active[:1762]] != list(range(1, 1763)) or
            [active[t-1][5] for t in (1150, 1550, 1658, 1758)] != [2048, 8, 1, 1]):
        raise ValueError('Missing last pickup or Save and Quit')
    for r in active[399:1550]:
        if r[4] <= 1149 or r[4] >= 1300:
            count = int(r[4] <= 1149)
            if r[6:14] != (second, second, 2, first, count, count, count, 0) or r[15].bit_count() != count:
                raise ValueError('Wrong actor count before saving')
    rows = read(folder/'Pa2042.bin', 3000)
    check_empty_visit(rows, second, first)
    if list(struct.iter_unpack('<5I', (folder/'Seat2042.bin').read_bytes())) != [
            (t, first, seat, displaced, empty) for t in (400, 1400)]:
        raise ValueError('Wrong live pocket or dresser after recovery')
    print(2042, i, 'last pickup persisted')


def check_empty_visit(rows, second, first):
    active = [r for r in rows if r[6]]
    if rows[0][2] != 94 or [r[4] for r in active[:1400]] != list(range(1, 1401)):
        raise ValueError('Incomplete empty layout visit')
    for r in active:
        if r[5:14] != (0, second, second, 3, first, 0, 0, 0, 0) or r[15]:
            raise ValueError('Unexpected input, resident or stale display after last pickup')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    for run in (*range(2025, 2033), 2034, 2035, 2036):
        for profile in range(4):
            compare(args.root, run, profile)
    for profile in range(4):
        cold_reload(args.root, profile, 2037)
        cold_reload(args.root, profile, 2039)
        cold_reload(args.root, profile, 2040)
        last_pickup(args.root, profile)
