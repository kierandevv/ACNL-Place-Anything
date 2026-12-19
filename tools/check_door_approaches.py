"""Verify 32-record single-pool startup and three actual house round trips."""
import csv
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_dense_returns import attached
from check_layout import check_buildings, check_town, resident_key
from check_pickup_interruptions import KEY, ROW, inventories, layout, layout_files
from check_table_waits import expected_files


def x(row):
    return struct.unpack('<f', struct.pack('<I', row[5]))[0]


def check(root, run, n, lab):
    seed = root/f'dense2203{lab}'
    prior = inventories((seed/'garden_plus.dat').read_bytes())
    post = root/f'mount{run}{lab}/post'
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    if (resident_key(data, 1) != KEY or inventories(data) != prior
            or layout_files(post) != expected_files(root/f'mount2186{lab}/post',
                                                    prior['Player 1 dresser'], True)):
        raise ValueError('Inventory or layout mismatch')
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
    if (rooms != [94, 99, 0, 3, 0, 3, 0, 3, 0] or len(rows) != 6000
            or any(r[:2] != (n, i) for i, r in enumerate(rows))):
        raise ValueError(f'Unexpected house route {rooms}')
    for visit in range(4):
        play = [r for r in rows if r[3] >> 16 == visit]
        if len(play) < 520 or any(r[2] or r[3] & 65535 != t for t, r in enumerate(play)):
            raise ValueError('Missing town updates')
        if visit in (1, 2):
            direction = 0x20000000 if visit == 1 else 0x10000000
            if (x(play[0]) != (1600 if visit == 1 else 1056)
                    or play[45][4] & 0xf0000000 != direction
                    or abs(x(play[490])-x(play[0])) < 100
                    or any(abs(x(a)-x(b)) > 6 for a, b in zip(play, play[1:520]))):
                raise ValueError('Incorrect stick approach or position jump')
        elif x(play[0]) != 1296:
            raise ValueError('Incorrect stationary approach')
        records = layout(n, 1)
        for row in play[420:520]:
            if row[60] != row[6] or row[60] != play[490][60] or row[63] < 384*1024:
                raise ValueError(f'Unstable actors or structure reserve at {row[3]}')
            attached(row, records)
        count = play[490][60].bit_count()
        failures = sum((r[62] & 255) == 53 for r in play[:520])
        evicted = sum(r[62] >> 31 for r in play[:520])
        if run == 2264 and count != 32:
            raise ValueError(f'Incomplete cluster {lab} visit {visit}')
        yield [run, lab, visit, round(x(play[490]), 2), count, failures, evicted,
               play[490][61], min(r[63] for r in play[100:520])]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'visit', 'end_x', 'ready', 'model_refusals',
                     'pressure_evictions', 'model_opening', 'min_structure'])
    for run in (2252, 2256, 2264):
        for n, lab in enumerate('ABCDUVYZ'):
            writer.writerows(check(Path(sys.argv[1]), run, n, lab))
