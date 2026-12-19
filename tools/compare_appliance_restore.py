"""Replay class 10 startup and saved power checks on private EUR WA snapshots."""
import argparse
from pathlib import Path
import struct

from check_layout import fingerprint
from compare_eject import read
from service_saves import snapshot

ORDER = (0x2c40, 0x2b45, 0x2c41, 0x2e50, 0x2e56, 0x2e57, 0x2e58, 0x2ecd, 0x2f9c, 0x2c40)
LOOP = {0x2c40: 0x841, 0x2c41: 0x844, 0x2b45: 0x83e, 0x2e50: 0x8f8,
        0x2e56: 0x8fb, 0x2e57: 0x8fe, 0x2e58: 0x901, 0x2ecd: 0, 0x2f9c: 0x9cb}


COLD = {
    1832: (0x2c40, 0x2c41, 0x2b45, 0x2e57),
    1837: (0x2e50, 0x2e56, 0x2ecd, 0x2f9c),
    1841: (0x2e58, 0x2e57, 0x2e50, 0x2ecd),
}


def initial_pose(item):
    return 1 if item in (0x2c40, 0x2c41, 0x2f9c) else 3


def placement(item, power):
    # Facing north from (40,31), the spherical radar occupies rows 29 and 30.
    z = 29 if item == 0x2e58 else 30
    return struct.pack('<I6B', item, 40, z, power*4, 12, 159, 112)


def check_rest(rows, item, pose, state, handles):
    # Allow a recurring effect to release between starts. Reject any
    # opening or closing cue, including before the model becomes ready.
    live = {v for row in rows for v in row[handles:handles+2] if v}
    expected = {0x1000000+LOOP[item]} if pose == 3 and LOOP[item] else set()
    if live != expected:
        raise ValueError(f'{item:04X} restore cues {live}, expected {expected}')
    if pose == 3 and item in (0x2c40, 0x2c41, 0x2b45) and any(
            not any(row[handles:handles+2]) for row in rows[-100:]):
        raise ValueError('Lost the steady motor')
    ready = [row[state] for row in rows if row[12] == 2]
    if len(ready) < 100 or any(x != pose for x in ready):
        raise ValueError(f'{item:04X} wrong restored pose')


def room_pair(room, town, item, changed):
    if len(room) != 1600 or len(town) != 1600:
        raise ValueError('Incomplete room trial')
    initial = initial_pose(item)
    pose = 4-initial if changed else initial
    for rows, scene in ((room, 3), (town, 0)):
        if any(rows[t][15] != (int(changed) if t < 800 else 1)
               for t in (*range(520, 525), *range(1320, 1325))):
            raise ValueError('Wrong switch press')
        if (any(r[0] != item or r[14] != scene or r[6] != (3 if t >= 800 else 0)
                for t, r in enumerate(rows)) or rows[510][5] != initial or
                rows[790][5] != pose or rows[1500][5] != 4-pose or
                rows[1521][2] != item or rows[-1][13]):
            raise ValueError('Wrong placement, return or pickup')
        check_rest(rows[810:1320], item, pose, 5, 8)
    if town[790][7] != (pose+1)//2+1 or town[1250][7] != town[790][7]:
        raise ValueError('Stored power changed during visit')
    for t in range(1200, 1600):
        if any(room[t][k] != town[t][k] for k in (2, 4, 5, 12, 15)):
            raise ValueError(f'State or animation mismatch at {t}')
    def new_cues(rows):
        return {cue: next(t for t in range(1326, 1521) if cue in rows[t][8:10])
                for cue in {v for r in rows[1326:1521] for v in r[8:10] if v}
                if cue not in rows[1325][8:10]}
    if not new_cues(room) or new_cues(room) != new_cues(town):
        raise ValueError('First switch cue mismatch after return')


def rooms(root):
    for run in (1830, 1831, 1836):
        order = ORDER if run != 1836 else (0x2e57, 0x2c40)
        for col, pair in enumerate(('AC', 'BD')):
            count = len(order)//2
            logs = []
            for n in pair:
                interrupted = run == 1831 and n == 'B'
                rows = read(root/f'azdense{n}/user/sdmc/Vapecord/Pa{run}.bin',
                            7200 if interrupted else count*1600)
                if interrupted and rows[-1][3:5] != (42, 28):
                    raise ValueError('Unexpected indoor interruption')
                logs.append(rows)
            for j, item in enumerate(order[col::2]):
                if run == 1831 and j == 4 and col == 1:
                    continue  # Native action 42. Repeated in R1836 B/D.
                room, town = [log[j*1600:(j+1)*1600] for log in logs]
                room_pair(room, town, item, run == 1830)
    print('21 paired returns, one interrupted indoor repeat excluded')


def cold(root, name, item, first):
    start = root/'coldMotor1753/start'
    key = fingerprint((start/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    previous, baseline, original, journal = snapshot(start, key, 16, 20)
    prior = original
    for step, run in enumerate(range(first, first+4)):
        folder = root/f'coldAppliances{first}/{run}/{name}'
        outside = step < 2
        gen = min(17+step, 19)
        garden, inv, raw, pending = snapshot(folder, key, gen, 20+outside)
        if step < 3:
            if garden == previous or pending[1816:1824] != garden[160:164]+garden[0x6c28:0x6c2c]:
                raise ValueError('Missing save or wrong journal stamp')
            if (folder/f'Outdoor-{key:08X}-{1-gen%2}.bin').read_bytes() != prior:
                raise ValueError('Damaged fallback')
        elif pending != journal or raw != prior:
            raise ValueError('Passive boot changed the layout')
        initial = initial_pose(item)
        pose = 4-initial if step == 0 else initial
        power = (pose+1)//2
        payload = bytearray(original[12:-4])
        if outside:
            payload[:10] = placement(item, power)
        expected = baseline.copy()
        field, index = ('Player 1 dresser', 159) if outside else ('Player 1 pockets', 12)
        slots = bytearray(expected[field])
        if struct.unpack_from('<I', slots, 4*index)[0] != 0x7ffe:
            raise ValueError('Occupied test slot')
        struct.pack_into('<I', slots, 4*index, item)
        expected[field] = bytes(slots)
        if inv != expected or raw[12:-4] != payload:
            raise ValueError(f'Unexpected inventory or layout in {folder}')
        prior, previous, journal = raw, garden, pending
        rows = read(root/f'azdense{name}/user/sdmc/Vapecord/Pa{run}.bin', 2000 if step == 3 else 1640)
        if any(r[0] != item for r in rows):
            raise ValueError('Wrong appliance')
        if step < 3 and rows[1400][14:] != (1400, 8):
            raise ValueError('Missing save request')
        if step == 3 and any(row[2] != item or any(row[8:12]) or row[14] for row in rows):
            raise ValueError('Passive restart changed ownership')
        if step in (1, 2):
            check_rest(rows[:800], item, 4-initial if step == 1 else initial, 13, 6)
        if outside:
            if any(row[5] != power or row[13] != 2*power-1 or row[11] != item
                   for row in rows[1000:1400]):
                raise ValueError('Wrong pose or reservation before saving')
        elif any(row[2] != item or any(row[8:12]) for row in rows[810:1400]):
            raise ValueError('Item lost or still reserved')
    print(f'{name} {item:04X} three saves and final pickup reload passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    rooms(root)
    if {item for group in COLD.values() for item in group} != set(ORDER):
        raise ValueError('Cold trials must cover the floor catalogue')
    for first, items in COLD.items():
        for name, item in zip('UVYZ', items, strict=True):
            cold(root, name, item, first)
