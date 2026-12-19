"""Verify repeated 32-piece distance returns in developed EUR WA towns."""
import csv
from pathlib import Path
import struct
import sys

from check_layout import check_buildings, check_town, resident_key
from check_pickup_interruptions import KEY, ROW, inventories, layout, layout_files, actor
from check_table_waits import expected_files


def attached(row, records):
    for k in range(8):
        if not row[6] & (1 << (k+4)):
            if any(actor(row, k)) or row[56+k//2]:
                raise ValueError('Partial table')
            continue
        item, x, z, turn, power, _ = records[k+4]
        table = row[56+k//2]
        if table & 65535 != 0x29f0 or actor(row, k)[:10] != (
                item, power-1, power-1, power, 0, turn*16384,
                x*32+16, 136, z*32+16, table >> 16):
            raise ValueError(f'Attachment {k} at {row[3]}')


def check(root, run, n, lab):
    source = root/f'dense2203{lab}'
    prior = bytearray((source/'garden_plus.dat').read_bytes())
    traced = run >= 2243
    if run >= 2239:
        style = 'C' if lab == 'C' else 'B'
        town = (root/f'start1970{style}.dat').read_bytes()
        prior[0x4be80:0x5033c] = town[0x4be80:0x5033c]
        source = root/f'trip2234{lab}'
    inv = inventories(prior)
    dresser = inv['Player 1 dresser']
    if ((source/'garden_plus.dat').read_bytes() != prior
            or layout_files(source) != expected_files(root/f'mount2178{lab}/post', dresser, True)):
        raise ValueError('Fixture mismatch')
    post = root/f'mount{run}{lab}/post'
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    if (inventories(data) != inv or resident_key(data, 1) != KEY
            or layout_files(post) != expected_files(root/f'mount2186{lab}/post', dresser, True)):
        raise ValueError('Changed inventory or layout')
    styles = len(set(data[0x4be88:0x4bf50:4]))
    if data[0x4be84] != 50 or styles != (32 if run < 2239 else 40 if lab == 'C' else 26):
        raise ValueError('Building mix')
    log = (root/f'wall{run}{lab}.log').read_text(errors='replace')
    prefix = 'LayeredFS replacement file in use for /Strc/'
    paths = {line.split(prefix)[1] for line in log.splitlines() if prefix in line}
    if len(paths) != 318:
        raise ValueError(f'Unexpected replacement count {len(paths)}')
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != 7400 or len(play) < 5260 or rows[-1][2] != 0
            or any(r[:2] != (n, i) for i, r in enumerate(rows))
            or any(r[2:4] != (0, t) for t, r in enumerate(play))
            or (not traced and any(r[4] or r[7] != 42 for r in play))):
        raise ValueError('Incomplete route')
    records = layout(n, 1)
    if any(r[60] != 0xffffffff for r in play[520:700]):
        raise ValueError('Initial cluster incomplete')
    minimum = min(r[63] for r in play[100:])
    if minimum < 384*1024:
        raise ValueError('Structure reserve')
    empty = set()
    counts = []
    times = []
    for t in range(700, 5260, 380):
        for row in play[t+120:t+160]:
            if (not traced and row[5]) or row[6] or row[60]:
                raise ValueError('Failed to unload')
            empty.add(row[61])
        near = play[t+160:t+380]
        if traced:
            for i in ((0, 120) if run == 2244 else (0,)):
                if (near[i][5], near[i][7]) != struct.unpack('<II', struct.pack('<ff', 1296, 879)):
                    raise ValueError('Unexpected approach position')
            if run == 2243 and lab == 'D' and t == 1080:
                if near[3][4] != 9 or any(
                        not 878.77 < struct.unpack('<f', struct.pack('<I', r[7]))[0] < 878.79
                        for r in near[1:]):
                    raise ValueError('Unexpected D clearance trace')
                if any(r[6] != 0xffffffce or r[61] < 96000 for r in near[-20:]):
                    raise ValueError('Unexpected D memory or missing records')
        count = near[-1][60].bit_count()
        counts.append(count)
        if count == 32:
            times.append(1+max(i for i, r in enumerate(near) if r[60] != 0xffffffff))
        for row in near[-20:]:
            if (row[60] != row[6] or row[6].bit_count() != count
                    or (not traced and row[5].bit_count() != count)):
                raise ValueError(f'Unstable at {row[3]}')
            if run == 2239 and lab == 'Y' and t in (4120, 4500):
                if row[6] != 0xffffffce or row[61] != 158408:
                    raise ValueError('Unexpected R2239 Y gap')
            attached(row, records)
    if len(empty) != 1 or min(empty) < 744*1024:
        raise ValueError('Unloaded opening changed')
    expected = 10 if run == 2239 and lab == 'Y' else 12
    if run == 2243 and lab == 'D':
        expected = 11
    if run != 2233 and counts.count(32) != expected:
        raise ValueError(f'Incomplete return R{run} {lab} {counts}')
    return [run, lab, styles, minimum, empty.pop(), min(counts), counts.count(32),
            max(times, default='')]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'styles', 'min_structure', 'empty_model',
                     'min_ready', 'full_returns', 'slowest_full_updates'])
    for run in (2233, 2238, 2239, 2243, 2244):
        for n, lab in enumerate('ABCDUVYZ'):
            writer.writerow(check(Path(sys.argv[1]), run, n, lab))
