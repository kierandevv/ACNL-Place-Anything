"""Check 53 floor pose models through three Save and Quit cycles on EUR WA."""
import csv
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_layout import (check_buildings, check_town, decode, pending_candidate,
                          resident_key)
from check_cold_slides import KEY, PREFIX
from check_recovery import inventories

ROW = struct.Struct('<64I')
SITES = ((40, 28), (39, 25), (42, 25), (39, 32), (42, 32), (45, 25), (45, 29))
EXTRA = {0x2bf4: 48, 0x2c1b: 42, 0x301d: 42}


def references():
    durations = {}
    with (Path(__file__).resolve().parents[1]/'docs/appliances.csv').open(newline='') as src:
        for row in csv.DictReader(src):
            changes = [tuple(map(int, step.split('@'))) for step in row['house switch'].split()]
            item = int(row['item'], 16)
            for (state, start), (end, stop) in zip(changes, changes[1:]):
                if (state, end) in ((0, 1), (2, 3)):
                    durations[item, end] = (int(row['kind']), stop-start)
    if len(durations) != 100:
        raise ValueError('Missing indoor reference')
    return durations


def check_pose(rows, index, item, initial, durations):
    k = 8+8*index
    kind = rows[250][k+1]
    extra = int(kind == 48)
    begin = initial*2-1+extra
    end = 4+2*extra-begin
    switch = 326+180*index
    transition = 0 if initial == 2 else 2+extra
    finish = next((t for t in range(switch, switch+150) if rows[t][k+2] == end), None)
    if finish is None:
        raise ValueError(f'{item:04X} never reached pose {end}')
    if item in EXTRA:
        if kind != EXTRA[item]:
            raise ValueError('Wrong special class')
    elif durations[item, end] != (kind, finish-switch):
        raise ValueError(f'{item:04X} transition duration {finish-switch}')
    # Two-cell furniture changes its pivot to the approached end.
    x, z = SITES[index]
    square = item in (0x2c91, 0x2e58, 0x3025, 0x3082)
    wide = item in (0x2a96, 0x2b45, 0x2e37, 0x2e56, 0x2e57, 0x2e63,
                    0x2f9c, 0x2fa2, 0x30a6, 0x30c6)
    for t in range(250, 1660):
        row = rows[t]
        pose = begin if t < switch else transition if t < finish else end
        if item == 0x2bf4 and initial == 2 and switch+40 <= t < finish:
            pose = 1
        saved = initial if t < switch else 3-initial
        base = 32 if square else 16
        pivot = x*32 + base
        valid_x = (pivot, pivot+32) if wide and t >= switch-45 else (pivot,)
        position = struct.unpack('<2f', struct.pack('<II', *row[k+6:k+8]))
        if row[k:k+6] != (item, kind, pose, saved, 2, 0) or position[0] not in valid_x or position[1] != z*32+base:
            raise ValueError(f'{item:04X} state at {t}: {row[k:k+6]}')
    return finish-switch


def compare(root):
    refs = references()
    seen = set()
    for lab in 'ABCDUVYZ':
        prior = root/f'poseSeed{lab}'
        inv = inventories((prior/'garden_plus.dat').read_bytes())
        for step in range(3):
            run = 2099+step
            initial = 1+step%2
            post = root/f'mount{run}{lab}/post'
            trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = list(ROW.iter_unpack(trace.read_bytes()))
            if (len(rows) != 4400 or any(t != r[1] for t, r in enumerate(rows)) or
                    [k for k, _ in groupby(rows, lambda r: r[2])] != [94, 99, 0, 96, 94]):
                raise ValueError(f'Incomplete boot R{run} {lab}')
            play = [r for r in rows if r[3] != 0xffffffff]
            if len(play) < 1912 or any(t != r[3] for t, r in enumerate(play)):
                raise ValueError('Missing gameplay samples')
            for t in range(280, 1580):
                age = (t-320)%180
                tap = 320 <= t < 1580
                if (play[t][4] != int(tap and age < 5) or
                        play[t][5] != (159 if tap and 2 <= age < 8 else 12)):
                    raise ValueError(f'Input or clip R{run} {lab} at {t}')
            previous = f'{PREFIX}-{step%2}.bin'
            old = (prior/previous).read_bytes()
            generation, records = decode(old, KEY, step%2)
            if (generation != 40+step or set(records) != set(range(7)) or
                    old != (post/previous).read_bytes() or play[250][7] != generation):
                raise ValueError('Incorrect prior layout')
            expected = bytearray(old)
            struct.pack_into('<I', expected, 8, generation+1)
            for index, (x, z) in enumerate(SITES):
                item = records[index][0]
                if records[index] != (item, x, z, 0, initial, 0):
                    raise ValueError('Unexpected initial record')
                check_pose(play, index, item, initial, refs)
                seen.add(item)
                expected[18+index*10] = (3-initial)<<2
            data = (post/'garden_plus.dat').read_bytes()
            check_buildings(data)
            check_town(data)
            if resident_key(data, 1) != KEY or inventories(data) != inv:
                raise ValueError('Resident or inventory changed')
            slot = (generation+1)%2
            raw = (post/f'{PREFIX}-{slot}.bin').read_bytes()
            decode(raw, KEY, slot)
            journal = (post/f'{PREFIX}.pending').read_bytes()
            stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
            if (raw[:-4] != expected[:-4] or raw != journal[:1816] or not pending_candidate(
                    journal, KEY, stamp, inv['Player 1 dresser'], generation)):
                raise ValueError('Incorrect saved poses or recovery copy')
            prior = post
    if seen != {item for item, _ in refs} | set(EXTRA):
        raise ValueError('Incomplete floor pose coverage')
    print(len(seen), 'floor models, 24 saves, 168 taps and both resting poses verified')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
