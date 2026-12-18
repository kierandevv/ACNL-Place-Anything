"""Audit the EUR WA large furniture save, blocked return and pickup trials."""
import argparse
from pathlib import Path
import struct

import catalog
from check_layout import fingerprint
from compare_large_visits import changes, packed, position
from compare_turn_pickup import read
from service_saves import snapshot

EMPTY = 0x7ffe


def trials(start, pickup, final, item, six, turn):
    anchor = packed(40 + int(six and turn), 28, 3 if turn else 0, 12)
    if any(r[0] != item for rows in (start, pickup, final) for r in rows):
        raise ValueError('Item changed between trials')
    initial = packed(40, 29, 0, 12)
    records = [(0, 0), (458, initial), (644, initial-256)]
    if turn:
        records.append((878, anchor))
    if changes(start, 8) != records or start[645][4] != 163 or (turn and start[879][4] != 165):
        raise ValueError('Push or turn')
    if changes(start, 2) != [(0, EMPTY), (320, item), (458, EMPTY)]:
        raise ValueError('Display')
    for rows in (start, pickup):
        if rows[1400][15] != 8 or rows[1400][3] != 6 or rows[1402][3] != 15:
            raise ValueError('No save request')
    if changes(pickup, 2) != [(0, EMPTY), (540, 0x2a6c), (1150, EMPTY), (1201, item)]:
        raise ValueError('Full pocket or retry')
    if changes(pickup, 5) != [(0, 1), (540, 0), (1150, 1), (1201, 0)]:
        raise ValueError('Free pocket count')
    if changes(pickup, 8) != [(0, anchor), (1201, 0)]:
        raise ValueError('Missing placement or premature removal')
    # With no actor, the probe records player coordinates in words 6 and 7.
    if any(r[9] or r[13] or position(r) != (1296, 912) for r in pickup[:350]):
        raise ValueError('Restored on occupied ground')
    if position(pickup[350]) != (1328, 975) or not pickup[351][9]:
        raise ValueError('Failed to restore on clearing the footprint')
    if any(any(r[8:15]) for r in pickup[1201:1401]):
        raise ValueError('Stale reservation or live slot after pickup')
    if not all(pickup[t][15] == 2048 for t in (580, 1200)):
        raise ValueError('Missing pickup input')
    if pickup[581][3] != 41 or pickup[1202][4] != 37:
        raise ValueError('Missing refusal or pickup clip')
    bounds = packed(40 if six and turn else 39, 28 if six and not turn else 27, 42, 30)
    expected = start[1300]
    if (not expected[9] or expected[8] != anchor or expected[10:15] !=
            (160, item, 2, bounds, 49152 if turn else 0)):
        raise ValueError('Before save')
    for t, r in enumerate(pickup[:1201]):
        if r[10:12] != (160, item):
            raise ValueError(f'Dresser reservation at {t}')
        if t >= 352 and (not r[9] or r[6:9] != expected[6:9] or r[12:15] != expected[12:15]):
            raise ValueError(f'Restored pivot, footprint, phase or angle at {t}')
    if any(r[2] != item or r[5] or any(r[8:16]) for r in final):
        raise ValueError('Stale placement or lost item after second restart')


def files(root, name, base, item, six, turn):
    first = root/'start'
    key = fingerprint((first/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    previous, original, baseline, _ = snapshot(first, key, 16, 20)
    if any(baseline[12:22]):
        raise ValueError('Fixture layout slot occupied')
    last = fallback = baseline
    prior_pending = None
    for phase in range(3):
        folder = root/str(base+phase)/name
        generation = 17 if phase == 0 else 18
        garden, inv, layout, pending = snapshot(folder, key, generation, 21 if not phase else 20)
        if phase < 2 and garden == previous:
            raise ValueError('No new game save')
        # Boot sets the native in-session flag in the first player block.
        # The journal must still refer to the last explicit save.
        saved = previous if phase == 2 else garden
        if phase == 2:
            if (pending != prior_pending or layout != last or
                    garden[0x57aa] != (previous[0x57aa] | 2) or
                    garden[0xa4:0x57aa] != previous[0xa4:0x57aa] or
                    garden[0x57ab:0x6c28] != previous[0x57ab:0x6c28]):
                raise ValueError('Unexpected change on passive boot')
        if pending[1816:1824] != saved[0xa0:0xa4]+saved[0x6c28:0x6c2c]:
            raise ValueError('Journal stamps')
        if phase < 2:
            fallback = last
        if (folder/f'Outdoor-{key:08X}-{1-generation%2}.bin').read_bytes() != fallback:
            raise ValueError('Previous layout overwritten')
        expected = original.copy()
        payload = bytearray(baseline[12:-4])
        field, offset = ('Player 1 dresser', 159) if not phase else ('Player 1 pockets', 12)
        target = bytearray(original[field])
        if struct.unpack_from('<I', target, offset*4)[0] != EMPTY:
            raise ValueError('Fixture slot is occupied')
        struct.pack_into('<I', target, offset*4, item)
        expected[field] = bytes(target)
        if not phase:
            flags = (3 if turn else 0) | (4 if item == 0x303a else 0)
            struct.pack_into('<I6B', payload, 0, item, 40+int(six and turn), 28, flags, 12, 159, 112)
        if inv != expected or layout[12:-4] != payload:
            raise ValueError(f'Inventory or layout after phase {phase}')
        last, previous, prior_pending = layout, garden, pending


def opening(root, folder):
    # R1632 forks the closed R1623 Y save. The pose replaces the empty
    # pocket count in this pair only. State 2 is the opening animation.
    before = read(folder/'Pa1632.bin', 1640)
    after = read(folder/'Pa1633.bin', 2000)
    if changes(before, 5) != [(0, 999), (351, 0), (352, 1), (586, 2), (675, 3)]:
        raise ValueError('Closed restore or opening animation')
    if changes(after, 5) != [(0, 999), (351, 0), (352, 3)]:
        raise ValueError('Open restore')
    if before[580][15] != 1 or before[1400][15] != 8 or any(r[15] for r in after):
        raise ValueError('Wrong opening controls')
    for rows in (before, after):
        for r in rows[352:1401]:
            if (r[0] != 0x303a or r[2] != EMPTY or not r[9] or r[8] != packed(40, 28, 3, 12)
                    or r[10:15] != (160, 0x303a, 2, packed(39, 27, 42, 30), 49152)):
                raise ValueError('Wrong 303A ownership or orientation')
    source = root/'1623'/'Y'
    key = fingerprint((source/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    _, inventory, closed, _ = snapshot(source, key, 17, 21)
    garden, saved, opened, pending = snapshot(root/'1632'/'U', key, 18, 21)
    _, loaded, restored, journal = snapshot(root/'1633'/'U', key, 18, 21)
    expected = bytearray(closed[12:-4])
    if expected[6] != 7:
        raise ValueError('Missing closed state')
    expected[6] = 11
    if (inventory != saved or saved != loaded or opened[12:-4] != expected or opened != restored
            or pending != journal or pending[1816:1824] != garden[0xa0:0xa4]+garden[0x6c28:0x6c2c]):
        raise ValueError('Unexpected 303A save change')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='Private start and numbered save snapshots')
    parser.add_argument('profiles', type=Path, nargs=4, help='U V Y Z trace folders')
    parser.add_argument('--catalog', required=True, type=Path)
    args = parser.parse_args()
    data = args.catalog.read_bytes()
    shapes = {int(r[0], 16): r[4] for r in catalog.checklist(data, catalog.audit(data))
              if r[1] in ('candidate', 'large trial') and r[4] in (3, 4)}
    seen = set()
    for base in range(1611, 1632, 3):
        for name, folder in zip('UVYZ', args.profiles):
            start, pickup, final = (read(folder/f'Pa{base+i}.bin', count)
                                    for i, count in enumerate((1640, 1640, 2000)))
            item = start[0][0]
            turn = base != 1611 or name in 'YZ'
            if item not in shapes or (turn and item in seen):
                raise ValueError(f'Unexpected model {item:04X}')
            if base == 1611 and item != (0x2f48 if name in 'UY' else 0x3039):
                raise ValueError('Unexpected push control')
            try:
                trials(start, pickup, final, item, shapes[item] == 3, turn)
                files(args.root, name, base, item, shapes[item] == 3, turn)
            except ValueError as exc:
                raise ValueError(f'R{base} {name} {item:04X} {exc}') from exc
            if turn:
                seen.add(item)
    if seen != set(shapes):
        raise ValueError('Incomplete large furniture coverage')
    opening(args.root, args.profiles[0])
    print('Closed and open states verified on rotated 303A')
    print(f'{len(seen)} rotated models and two push controls passed both restarts')


if __name__ == '__main__':
    main()
