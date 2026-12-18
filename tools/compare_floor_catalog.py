"""Verify paired EUR WA floor trials using private Azahar traces."""
import argparse
import csv
from pathlib import Path

import catalog
from compare_eject import read
from compare_floor_sweep import onsets


# Indoor logger collision (R1291) and two unrelated action 42 interruptions.
INTERRUPTED = {(1291, 46), (1292, 61), (1292, 63), (1292, 65),
               (1313, 42), (1313, 44), (1313, 46)}


def series():
    yield 1291, 'UVYZ', 40, 520, 450
    for run in range(1292, 1298):
        yield run, 'UVYZ', 38 if run == 1297 else 40, 400, 330
    yield 1298, 'ABCD', 6, 520, 450
    yield 1304, '0123', 18, 520, 450
    yield 1311, 'ABCD', 18, 520, 450
    for run in (1312, 1313, 1314, 1316, 1319):
        yield run, 'UVYZ', {1316: 4, 1319: 32}.get(run, 28), 600, 500
    for run in range(1322, 1333):
        yield run, 'ABCD', 33 if run == 1332 else 40, 360, 290


def check(rows, pickup):
    item = rows[0][0]
    if (rows[15][3] != 1024 or rows[120][3] != 1 or rows[pickup][3] != 2048
            or any(r[0] != item or r[2] != (0x7ffe if 138 <= t <= pickup else item)
                   for t, r in enumerate(rows))):
        return 'inventory'
    actor = rows[138][9]
    if not actor or any(r[9] != (actor if 138 <= t < pickup+8 else 0) for t, r in enumerate(rows)):
        return 'lifetime'
    if any(r[5] != (0 if t < 184 else 1 if t == 184 else 2 if t <= pickup else 6)
           for t, r in enumerate(rows[138:pickup+8], 138)):
        return 'phase'
    if any(r[4] != 26 for r in rows[17:233]):
        return 'pocket clip'
    if any(r[4] != (37 if 2 <= t < 28 else 12)
           for t, r in enumerate(rows[pickup:pickup+32])):
        return 'pickup'
    if (165, 0x1000950) not in onsets(rows, 138, 184):
        return 'growth sound'
    if (pickup+1, 0x1000951) not in onsets(rows, pickup, pickup+8):
        return 'shrink sound'
    return ''


def audit(folders, spec):
    run, profiles, count, length, pickup = spec
    traces = [read(folders[n]/f'Pa{run}.bin', count*length) for n in profiles]
    for i in range(count):
        for col in (0, 1):
            room, town = [traces[k][i*length:(i+1)*length] for k in (col, col+2)]
            item = room[0][0]
            if town[0][0] != item:
                raise ValueError(f'R{run} item mismatch')
            ends = [next((j for j in range(138, 260) if rows[j][4] == 12), -1)
                    for rows in (room, town)]
            yield [f'{item:04X}', run, 2*i+col, check(room, pickup), check(town, pickup), *ends]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs=12, help='A B C D U V Y Z 0 1 2 3 trace directories')
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = args.catalog.read_bytes()
    floor = {row[0] for row in catalog.checklist(data, catalog.audit(data)) if row[1] != 'wall'}
    folders = dict(zip('ABCDUVYZ0123', args.folders))
    results = {}
    for spec in series():
        for item, run, index, room, town, first, second in audit(folders, spec):
            if (run, index) in INTERRUPTED:
                if room == '' or town != '':
                    raise ValueError(f'R{run} {item} unexpected fixture result')
                continue
            if room or town or first != 233 or second-first not in (2, 3):
                raise ValueError(f'R{run} {item} room={room} town={town} close={first}/{second}')
            # Prefer the latest successful repeat. Account for every ID
            # against Item.bin even if an interrupted fixture was skipped.
            results[item] = [item, run, index, first, second]
    if len(floor) != 1654 or set(results) != floor:
        raise ValueError(f'Floor IDs differ {sorted(floor ^ results.keys())}')
    with args.output.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['item', 'run', 'index', 'room idle', 'town idle'])
        writer.writerows(results[item] for item in sorted(results))


if __name__ == '__main__':
    main()
