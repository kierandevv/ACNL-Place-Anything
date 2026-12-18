"""Audit display, a second save, pickup and a final reload in the 31-piece towns."""
from pathlib import Path
import struct

from check_layout import check_buildings, decode, fingerprint
from check_recovery import inventories


def snapshot(folder, key, generation, count):
    garden = (folder/'garden_plus.dat').read_bytes()
    inv = inventories(garden)
    check_buildings(garden)
    if fingerprint(garden[0x5646:0x5646+44]) != key:
        raise ValueError('Resident changed')
    prefix = folder/f'Outdoor-{key:08X}'
    raw = Path(f'{prefix}-{generation % 2}.bin').read_bytes()
    gen, pieces = decode(raw, key, generation % 2)
    if gen != generation or len(pieces) != count:
        raise ValueError(f'Unexpected layout in {folder}')
    for shelf, record in pieces.items():
        if struct.unpack_from('<I', inv['Player 1 dresser'], shelf*4)[0] != record[0]:
            raise ValueError(f'Missing dresser reservation at {shelf}')
    pending = prefix.with_suffix('.pending').read_bytes()
    if (len(pending) != 1828 or pending[:1816] != raw
            or fingerprint(pending[:-4]) != struct.unpack_from('<I', pending, 1824)[0]):
        raise ValueError('Pending copy does not match published layout')
    return garden, inv, raw, pending


def snapshots(directory, item, index, x, first_run, generation):
    first = directory/'before'
    key = fingerprint((first/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    previous, initial, baseline, journal = snapshot(first, key, generation, 31)
    payload = bytearray(baseline[12:-4])
    if any(payload[index*10:index*10+10]):
        raise ValueError('Fixture slot already occupied')
    struct.pack_into('<I6B', payload, index*10, item, x, 27, 0, 12, 159, 112)
    fallback = baseline
    for step in range(4):
        run = first_run + step
        folder = directory/str(run)
        outside = step < 2
        garden, inv, raw, pending = snapshot(folder, key, generation + (1 if outside else 2), 31 + outside)
        if step == 2:
            fallback = journal[:1816]
        if (folder/f'Outdoor-{key:08X}-{fallback[8] & 1}.bin').read_bytes() != fallback:
            raise ValueError(f'R{run} overwritten fallback')
        if raw[12:-4] != (payload if outside else baseline[12:-4]):
            raise ValueError(f'R{run} changed layout')
        if step < 3 and garden == previous:
            raise ValueError(f'R{run} save did not change')
        if step in (0, 2):
            if pending[1816:1824] != garden[0xa0:0xa4] + garden[0x6c28:0x6c2c]:
                raise ValueError(f'R{run} wrong pending stamp')
        elif pending != journal:
            raise ValueError(f'R{run} unexpected layout write')
        yield run, initial, inv, outside
        previous, journal = garden, pending
