"""Audit two disposable EUR WA towns across disposal, cancellation and pickup."""
import argparse
from pathlib import Path
import struct

from check_layout import check_buildings, decode, fingerprint
from check_recovery import inventories
from compare_bins import EMPTY
from compare_eject import read


def expected_inventory(original, item, removed, outside):
    result = original.copy()
    pockets = bytearray(original['Player 1 pockets'])
    dresser = bytearray(original['Player 1 dresser'])
    if (struct.unpack_from('<4I', pockets, 48) != (0x2c46, 0x2e71, 0x2c4b, 0x3039)
            or struct.unpack_from('<I', dresser, 159*4)[0] != EMPTY):
        raise ValueError('Unexpected initial inventory')
    struct.pack_into('<I', pockets, 48, EMPTY if outside else item)
    if removed:
        struct.pack_into('<II', pockets, 56, EMPTY, EMPTY)
    if outside:
        struct.pack_into('<I', dresser, 159*4, item)
    result['Player 1 pockets'] = bytes(pockets)
    result['Player 1 dresser'] = bytes(dresser)
    return result


def snapshot(folder, key, generation):
    garden = (folder/'garden_plus.dat').read_bytes()
    inv = inventories(garden)
    check_buildings(garden)
    if fingerprint(garden[0x5646:0x5646+44]) != key:
        raise ValueError('Resident changed')
    prefix = folder/f'Outdoor-{key:08X}'
    raw = Path(f'{prefix}-{generation % 2}.bin').read_bytes()
    gen, pieces = decode(raw, key, generation % 2)
    if gen != generation or len(pieces) != (32 if generation == 18 else 31):
        raise ValueError(f'Unexpected layout in {folder}')
    for shelf, record in pieces.items():
        if struct.unpack_from('<I', inv['Player 1 dresser'], shelf*4)[0] != record[0]:
            raise ValueError(f'Missing dresser reservation at {shelf}')
    pending = prefix.with_suffix('.pending').read_bytes()
    if (len(pending) != 1828 or pending[:1816] != raw
            or fingerprint(pending[:-4]) != struct.unpack_from('<I', pending, 1824)[0]):
        raise ValueError('Pending copy does not match published layout')
    return garden, inv, raw, pending


def live(rows, item, run):
    confirm_run = 886 if item == 0x2bf5 else 887
    stop = len(rows) if run == 889 else 1560
    for row in rows[240:stop]:
        t = row[1]
        displayed = (run == 886 and t >= 483) or run == 887 or (run == 888 and t < 741)
        removed = run > confirm_run or (run == confirm_run and t >= 931)
        pockets = (EMPTY, EMPTY) if removed else (0x2c4b, 0x3039)
        pocket = 0x2c46 if run == 886 and t < 330 else EMPTY if displayed else item
        reservation = (1, 159, item) if displayed else (0, 999, 0)
        if (row[0] != item or row[2] != pocket or tuple(row[4:6]) != pockets
                or row[11] != 0x2e71 or tuple(row[8:11]) != reservation
                or row[6].bit_count() != 31 + displayed):
            raise ValueError(f'R{run} inventory or actor mismatch at {t}')
        if t >= 720:
            closing = 931 if run == confirm_run else 926
            picker = run <= 887 and 749 <= t < closing
            if row[3] != (42 if picker else 0):
                raise ValueError(f'R{run} wrong menu at {t}')
            if run <= 887 and 920 <= t < closing:
                result = (0xc000, 1) if run == confirm_run else (0, 0)
                if tuple(row[12:14]) != result:
                    raise ValueError(f'R{run} wrong selection at {t}')
    if rows[stop-1][14] != 6 or (run < 889 and rows[1560][7] != 8):
        raise ValueError(f'R{run} incomplete interaction')


def verify(directory, traces, item):
    first = directory/'before'
    key = fingerprint((first/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    previous, initial, baseline, journal = snapshot(first, key, 17)
    payload = bytearray(baseline[12:-4])
    index, x = (1, 40) if item == 0x2bf5 else (5, 43)
    if any(payload[index*10:index*10+10]):
        raise ValueError('Fixture slot already occupied')
    struct.pack_into('<I6B', payload, index*10, item, x, 27, 0, 12, 159, 112)
    fallback = baseline
    for run in range(886, 890):
        folder = directory/str(run)
        outside = run < 888
        garden, inv, raw, pending = snapshot(folder, key, 18 if outside else 19)
        if run == 888:
            fallback = journal[:1816]
        if (folder/f'Outdoor-{key:08X}-{int(outside)}.bin').read_bytes() != fallback:
            raise ValueError(f'R{run} overwritten fallback')
        removed = run != 886 or item == 0x2bf5
        if inv != expected_inventory(initial, item, removed, outside):
            raise ValueError(f'R{run} unexpected pocket or dresser change')
        if raw[12:-4] != (payload if outside else baseline[12:-4]):
            raise ValueError(f'R{run} changed layout')
        if run < 889 and garden == previous:
            raise ValueError(f'R{run} save did not change')
        if run in (886, 888):
            if pending[1816:1824] != garden[0xa0:0xa4] + garden[0x6c28:0x6c2c]:
                raise ValueError(f'R{run} wrong pending stamp')
        elif pending != journal:
            raise ValueError(f'R{run} unexpected layout write')
        live(read(traces/f'Pa{run}.bin', 2300 if run == 889 else 1800), item, run)
        previous, journal = garden, pending


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshots', type=Path, help='Parent of S and T snapshot directories')
    parser.add_argument('profiles', type=Path, nargs=2, help='S and T Vapecord folders')
    args = parser.parse_args()
    for label, folder, model in zip('ST', args.profiles, (0x2bf5, 0x2bf8)):
        verify(args.snapshots/label, folder, model)
        print(f'{model:04X} passed three saves, cancellation, disposal, pickup and final reload')
