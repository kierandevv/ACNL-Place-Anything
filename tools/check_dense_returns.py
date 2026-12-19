"""Verify repeated 32-piece distance returns in developed EUR WA towns."""
import csv
from pathlib import Path
import struct
import sys

from check_layout import check_buildings, check_town, pending_candidate, resident_key
from check_pickup_interruptions import KEY, PREFIX, ROW, inventories, layout, layout_files, actor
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
    actual = layout_files(post)
    expected_files_after = expected_files(root/f'mount2186{lab}/post', dresser, True)
    if run >= 2570:
        # A later native save has different player checksums. Match the
        # pending layout to that save, retaining the exact layout comparison.
        name = f'{PREFIX}.pending'
        journal = actual.pop(name)
        stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
        if (journal[:1816] != expected_files_after.pop(name)[:1816] or
                not pending_candidate(journal, KEY, stamp, dresser, 41)):
            raise ValueError('Incorrect pending layout or save stamp')
    if (inventories(data) != inv or resident_key(data, 1) != KEY
            or actual != expected_files_after):
        raise ValueError('Changed inventory or layout')
    styles = len(set(data[0x4be88:0x4bf50:4]))
    if data[0x4be84] != 50 or styles != (32 if run < 2239 else 40 if lab == 'C' else 26):
        raise ValueError('Building mix')
    log = (root/f'wall{run}{lab}.log').read_text(errors='replace')
    prefix = 'LayeredFS replacement file in use for /Strc/'
    paths = {line.split(prefix)[1] for line in log.splitlines() if prefix in line}
    if run >= 2570 and ('unmapped' in log.lower() or 'Exception Type:' in log):
        raise ValueError('Emulator memory error')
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
    if run == 2572 and lab == 'Z':
        if (any(r[6] != 0x7bffffff for r in play[520:700]) or
                any(r[60] != 0x7bffffff for r in play[522:700])):
            raise ValueError('Unexpected initial reversal result')
    elif any(r[60] != 0xffffffff for r in play[520:700]):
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
            for i in ((0, 120) if run == 2244 or run >= 2571 else (0,)):
                z = 878.7791748046875 if run >= 2571 and not i else 879.
                if (near[i][5], near[i][7]) != struct.unpack('<II', struct.pack('<ff', 1296, z)):
                    raise ValueError('Unexpected approach position')
            if run == 2243 and lab == 'D' and t == 1080:
                if near[3][4] != 9 or any(
                        not 878.77 < struct.unpack('<f', struct.pack('<I', r[7]))[0] < 878.79
                        for r in near[1:]):
                    raise ValueError('Unexpected D clearance trace')
                if any(r[6] != 0xffffffce or r[61] < 96000 for r in near[-20:]):
                    raise ValueError('Unexpected D memory or missing records')
        if run >= 2571:
            if not any(r[4] & 1 for r in near[:120]) or any(r[6] & 0x31 for r in near[:121]):
                raise ValueError('Premature table or missing player refusal')
            if not near[121][4] & 4 or not near[121][6] & 1:
                raise ValueError('Table did not return on release')
            if run in (2575, 2576, 2578):
                # The waiting support is the last floor actor. Its two children
                # must both arrive without retiring anything already present.
                if ([r[6] for r in near[120:124]] !=
                        [0xffffffce, 0xffffffcf, 0xffffffef, 0xffffffff]
                        or any(r[62] >> 31 for r in near)
                        or any(r[6] != 0xffffffff for r in near[123:])):
                    raise ValueError('Unexpected late sibling order or pressure removal')
            if run == 2573:
                length = 5 if lab == 'D' else 9
                if (near[123][62] != 0xc00c0535 or not near[123][4] & 64
                        or sum(r[62] >> 31 for r in near) != length
                        or min(r[6].bit_count() for r in near[121:]) != 31-length):
                    raise ValueError('Unexpected pressure release')
            if run == 2572:
                if near[122][62] >> 8 & 255 != 5:
                    raise ValueError('Unexpected first sibling')
                if lab != 'D' and any(r[62] >> 31 for r in near):
                    raise ValueError('Unexpected retirement')
            if (run == 2571 and lab in 'DZ') or (run == 2572 and lab == 'D'):
                final = 0x7bdfffff if lab == 'D' else 0x7bffffff
                if any(r[6] != final or r[61] >= 96000 for r in near[-20:]):
                    raise ValueError('Unexpected late attachment result')
                expected_request = 0x80000535 if run == 2571 else 0x80000435
                if any(r[62] & 0x8000ffff != expected_request for r in near[123:137]):
                    raise ValueError('Expected consecutive model pressure removals')
        if run == 2570 and lab == 'C':
            trip = (t-700)//380+1
            if trip in (3, 8):
                required = 0xfbffffff if trip == 3 else 0xfffff3f7
                if any(r[6] != required or r[4] >> 16 != 1 or r[61] < 96000 for r in near[-20:]):
                    raise ValueError('Unexpected occupied footprint')
            if trip in (9, 12):
                released = 16 if trip == 9 else 157
                if (near[1][4] & 0xffff != 0x108 or any(r[6] & 0x31 for r in near[:released])
                        or near[released][4] & 0xffff != 4 or not near[released][6] & 1):
                    raise ValueError('Unexpected table refusal or retry')
        count = near[-1][60].bit_count()
        counts.append(count)
        if count == 32:
            times.append(1+max(i for i, r in enumerate(near) if r[60] != 0xffffffff))
        for row in near[-20:]:
            # A visitor left late on C trip 11. Record 23 joined at 4833
            # and reached its 30th matrix at 4862, two samples into the window.
            ready = row[6]
            if run == 2570 and lab == 'C' and row[3] in (4860, 4861):
                if play[4832][6] != 0xff7fffff or play[4833][6] != 0xffffffff:
                    raise ValueError('Unexpected late recovery')
                ready = 0xff7fffff
            if (row[60] != ready or row[6].bit_count() != count
                    or (not traced and row[5].bit_count() != count)):
                raise ValueError(f'Unstable at {row[3]}')
            if run == 2239 and lab == 'Y' and t in (4120, 4500):
                if row[6] != 0xffffffce or row[61] != 158408:
                    raise ValueError('Unexpected R2239 Y gap')
            attached(row, records)
    if run in (2575, 2576, 2578):
        added = 24576 if run == 2575 else 16384
        expected_open = 764616 + added if lab in 'ACDU' else 765148
        if empty != {expected_open}:
            raise ValueError('Unexpected single pool size')
    if run == 2574:
        # The opt-in primary pool is one page smaller than the single pool.
        expected_open = 760520 if lab in 'ACDU' else 761052
        if empty != {expected_open} or any(r[62] >> 31 for r in play[700:5260]):
            raise ValueError('Unexpected empty primary or pressure removal')
        if any(bool(r[4] & 0x8000) != (lab != 'B') for r in play[983:5260]):
            raise ValueError('Unexpected extra pool state')
    elif len(empty) != 1 or min(empty) < 744*1024:
        raise ValueError('Unloaded opening changed')
    expected = 10 if run == 2239 and lab == 'Y' else 12
    if run == 2570 and lab == 'C':
        expected = 10
    if (run == 2571 and lab in 'DZ') or (run == 2572 and lab == 'D'):
        expected = 0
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
    for run in (2233, 2238, 2239, 2243, 2244, 2570, 2571, 2572, 2573, 2574, 2575, 2576, 2578):
        for n, lab in enumerate('ABCDUVYZ'):
            if run != 2573 or lab in 'DZ':
                writer.writerow(check(Path(sys.argv[1]), run, n, lab))
