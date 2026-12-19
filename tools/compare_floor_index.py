"""Audit ordinary villager goals and side-by-side floor index checks."""
import argparse
from pathlib import Path
import struct

import numpy as np

from compare_panel_routes import check
from compare_turn_pickup import read
from compare_villager_crossings import handling

STEP = struct.Struct('<3I6f')


def schedules(folder, run):
    rows = read(folder/f'Pa{run}.bin', 6000)
    if any(r[3] or r[4:7] != (32, 16, 16) or r[14] for r in rows[240:]):
        raise ValueError('Overlap, incomplete layout or dropped samples')
    raw = (folder/f'Walk{run}.bin').read_bytes() if rows[-1][7] else b''
    changed = stops = count = 0
    for t, actor, flag, x, z, gx, gz, tx, tz in STEP.iter_unpack(raw):
        count += 1
        if not 0 < t < len(rows) or not actor or flag > 3:
            raise ValueError('Invalid walk sample')
        if bool(flag & 2) != ((gx, gz) != (tx, tz)):
            raise ValueError('Inconsistent redirection')
        if flag & 2:
            changed += 1
        if flag == 3:
            stops += 1
            if int(gx/32) not in (39, 40, 43, 44) or int(gz/32) not in (25, 27, 29, 31):
                raise ValueError('Stop outside panel footprint')
    if (count, changed, stops) != (rows[-1][7], rows[-1][13], rows[-1][15]):
        raise ValueError('Missing walk rows')
    return count, changed, stops, sum(r[2] > 0 for r in rows)


def index(folder, run, i):
    rows = np.asarray(read(folder/f'Pa{run}.bin', 3200), dtype='<u4')
    if np.any(rows[:, 15]) or not 0 < rows[-1, 14] < rows[-1, 13]:
        raise ValueError('Mismatched decisions or missing comparison')
    for k in range(8):
        if check(rows[k*400:(k+1)*400], i, k, run) is None:
            raise ValueError('Incomplete detour or return')
    return rows[-1, 13:15]


def panel_schedule(folders):
    totals = np.sum([schedules(p, 1911) for p in folders], axis=0)
    if not totals[1] or not totals[2] or not totals[3]:
        raise ValueError('Missing natural traffic or occupied goals')
    waits = []
    for folder in folders:
        rows = read(folder/'Pa1911.bin', 6000)
        if any(r[0] != (18 << 24 | 1 << 16 | 2027) for r in rows):
            raise ValueError('Unexpected schedule date')
        steps = list(STEP.iter_unpack((folder/'Walk1911.bin').read_bytes()))
        for i, (t, actor, flags, x, z, *_) in enumerate(steps):
            if flags != 3:
                continue
            # The next action may be idle, with no walking samples at all.
            # Count elapsed input polls until the same actor moves half a tile.
            for j in range(i+1, len(steps)):
                later, other, _, nx, nz, *_ = steps[j]
                if other == actor and (nx-x)**2 + (nz-z)**2 > 16**2:
                    waits.append(later-t)
                    break
            else:
                raise ValueError(f'No later movement after stop at {t} in {folder}')
    print('R1911 updates, redirects, stops, nearby polls', totals,
          'polls to later movement', min(waits), max(waits))


def conversation(folder, i, run):
    loaded = run == 1913
    rows = read(folder/f'Pa{run}.bin', 2400)
    counts = (32, 16, 16) if loaded else (0, 0, 0)
    if any(r[4:7] != counts for r in rows[240:]):
        raise ValueError(f'Unexpected panels or lamps in {folder}')
    player_x = 1328 if i%2 == 0 else 1360
    player_z = 976 if i < 2 else 912
    actor = rows[700][8]
    if not actor or rows[700][15] != 6:
        raise ValueError('Missing speaking partner or idle player')
    positions = np.asarray(rows, dtype='<u4')[:, 9:13].copy().view('<f4')
    if not np.allclose(positions[700], [player_x, player_z, player_x, 944], atol=1, rtol=0):
        raise ValueError('Wrong aisle approach')
    for t, row in enumerate(rows):
        button = 1 if 700 <= t < 704 else 2 if 800 <= t < 1900 and t%30 < 4 else 0
        if row[0] != button or (t >= 700 and (row[8] != actor or not row[11])):
            raise ValueError(f'Unexpected input or speaker at {t}')
    idle = next((t for t in range(701, len(rows)) if rows[t][15] == 6), None)
    if not idle or idle < 801 or any(r[15] != 15 for r in rows[701:idle]):
        raise ValueError('Missing sustained talk or return to idle')
    steps = list(STEP.iter_unpack((folder/f'Walk{run}.bin').read_bytes()))
    if len(steps) != rows[-1][7] or sum(bool(s[2]&2) for s in steps) != rows[-1][13]:
        raise ValueError('Incomplete walking trace')
    after = [s for s in steps if s[1] == actor and s[0] > idle]
    if not after or max((s[3]-player_x)**2 + (s[4]-944)**2 for s in after) < 32**2:
        raise ValueError('No resumed walk after conversation')
    crossings = sum(int(s[3]/32) in (39, 40, 43, 44) and int(s[4]/32) in (25, 27, 29, 31)
                    for s in after)
    if loaded and (crossings or any(r[3] for r in rows[240:])):
        raise ValueError('Panel overlap')
    if not loaded and not crossings:
        raise ValueError('Control missed the panel rows')
    stops = [s for s in after if s[2] == 3]
    if any(int(s[5]/32) not in (39, 40, 43, 44) or int(s[6]/32) not in (25, 27, 29, 31)
           for s in stops):
        raise ValueError('Conversation followed by stop outside a panel')
    return idle, len(after), crossings, sum(bool(s[2]&2) for s in after), len(stops)


def social(folders):
    panel_schedule(folders)
    for run in (1912, 1913):
        data = [conversation(folder, i, run) for i, folder in enumerate(folders)]
        idle, walks, crossings, redirects, stops = np.asarray(data).T
        print(f'R{run} idle at {idle}, speaker walks {walks.sum()}, panel cells {crossings.sum()}, '
              f'redirects {redirects.sum()}, stops {stops.sum()}')



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', nargs=4, type=Path, help='0 1 2 3')
    parser.add_argument('--social', action='store_true', help='Check R1911–13 with just the four panel folders')
    parser.add_argument('push', nargs='*', type=Path, help='A B C D U V Y Z')
    args = parser.parse_args()
    if args.social:
        if args.push:
            parser.error('--social expects only four panel folders')
        social(args.panel)
        return
    if len(args.push) != 8:
        parser.error('Expected eight push folders after the four panel folders')
    for run in (1673, 1674):
        totals = np.sum([schedules(p, run) for p in args.panel], axis=0)
        print(f'R{run} updates, redirects, stops, nearby polls', totals)
    for run in (1675, 1677):
        old, new = np.sum([index(p, run, i) for i, p in enumerate(args.panel)], axis=0)
        print(f'R{run} {old} to {new} slot checks, reduction {1-new/old:.2%}')
    for run in (1676, 1678):
        results = []
        for i, folder in enumerate(args.push):
            data = np.asarray(read(folder/f'Pa{run}.bin', 1200), dtype='<u4')
            if np.any(data[:, 12]):
                raise ValueError('Collision decision mismatch')
            results.append(handling(data, i, run))
        print(f'R{run} moving throws, pushes, returns', np.sum(results, axis=0))


if __name__ == '__main__':
    main()
