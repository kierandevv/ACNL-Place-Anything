"""Measure four table waits in paired EUR WA Azahar traces."""
import csv
from pathlib import Path
from statistics import mean
import struct
import sys

from check_layout import fingerprint, pending_candidate
from check_pickup_interruptions import (KEY, PREFIX, check_actors, inventories,
                                        layout, layout_files, snapshots)


def dense_slot(raw, dresser):
    data = bytearray(raw)
    for j in range(20):
        i = j+12
        item, = struct.unpack_from('<I', dresser, 4*i)
        if item not in (0x2d42, 0x2c7b):
            raise ValueError('Expected cushion or fan')
        x = (37, 39, 44, 45, 46)[j%5]
        struct.pack_into('<I6B', data, 12+10*i, item, x, 25+2*(j//5), 0, i%16, i, 112)
    struct.pack_into('<I', data, 1812, fingerprint(data[:1812]))
    return bytes(data)


def expected_files(folder, dresser, dense):
    files = layout_files(folder)
    if dense:
        for slot in (0, 1):
            name = f'{PREFIX}-{slot}.bin'
            files[name] = dense_slot(files[name], dresser)
        name = f'{PREFIX}.pending'
        buf = bytearray(files[name])
        buf[:1816] = files[f'{PREFIX}-0.bin']
        struct.pack_into('<I', buf, 1824, fingerprint(buf[:1824]))
        files[name] = bytes(buf)
    return files


def measure(root, run, n, lab):
    dense = run not in (2201, 2202, 2207, 2216)
    queued = run not in (2201, 2205, 2211)
    prior = root/f'mount2178{lab}/post'
    native = (prior/'garden_plus.dat').read_bytes()
    inv = inventories(native)
    dresser = inv['Player 1 dresser']
    if dense:
        seed = root/f'dense2203{lab}'
        if ((seed/'garden_plus.dat').read_bytes() != native
                or layout_files(seed) != expected_files(prior, dresser, True)):
            raise ValueError('Unexpected dense fixture')
    play, post, data = snapshots(root, lab, run)
    files = layout_files(post)
    if (inventories(data) != inv
            or files != expected_files(root/f'mount2186{lab}/post', dresser, dense)):
        raise ValueError('Inventory or layout changed')
    stamp = tuple(struct.unpack_from('<I', data, off)[0] for off in (0xa0, 0x6c28))
    candidate = pending_candidate(files[f'{PREFIX}.pending'], KEY, stamp, dresser, 41)
    count = 32 if dense else 12
    if not candidate or candidate[0] != 42 or len(candidate[1]) != count:
        raise ValueError('Backup mismatch')
    first = [next(t for t, r in enumerate(play) if r[56+i]) for i in range(4)]
    release = [420+n+(32 if n >= 4 and i >= 2 else 0) for i in range(4)]
    delays = [t-start for t, start in zip(first, release)]
    if (min(delays) < 1 or any(r[63] >> 16 != 3 for r in play[:max(release)+1])
            or any(r[4] or r[7] != 42 for r in play[:820])):
        raise ValueError('Invalid obstruction or input')
    for i in range(4):
        if any(any(r[8+i*12:20+i*12]) for r in play[:first[i]]):
            raise ValueError('Child before parent')
    check_actors(play[270:], n, 3, layout(n, 1), mask=3 if n%4 >= 2 else 1)
    settled = play[520][5].bit_count()
    # Preserve the observed shortfalls in the single-pool controls.
    limits = {2205: {'Y': 30, 'Z': 29}, 2206: {'D': 28, 'Z': 29},
              2208: {'D': 28, 'Z': 29}, 2217: {'Y': 30, 'Z': 29}}
    if settled != limits.get(run, {}).get(lab, count):
        raise ValueError(f'Unexpected actor count R{run} {lab}: {settled}')
    if run in (2216, 2217, 2221) and max(delays) > (6 if n < 4 else 9):
        raise ValueError(f'Late table R{run} {lab}')
    if any(row[5].bit_count() != settled or row[6] for row in play[520:]):
        raise ValueError(f'Unstable cluster R{run} {lab}')
    combined = run in (2202, 2206)
    if bool(any(r[63] & 1 for r in play[:280])) != combined:
        raise ValueError(f'Unexpected player obstruction R{run} {lab}')
    segments = []
    for start, end in ((100, 420), (520, 840)):
        rows = play[start:end]
        polls = sum(r[62] & 65535 for r in rows)
        probes = sum(r[62] >> 16 for r in rows)
        waits = sum(((r[63] >> 8) & 15).bit_count() for r in rows)
        if start == 100:
            if any(r[5].bit_count() != count-12 for r in rows):
                raise ValueError(f'Unexpected live count R{run} {lab}')
            if queued:
                if not 106 <= probes <= 107 or any(
                        r[6] != (3 if combined and r[3] <= 280 else 4) for r in rows):
                    raise ValueError(f'Queue coverage R{run} {lab}')
            elif probes or not waits:
                raise ValueError('Baseline missing')
        elif probes or waits:
            raise ValueError('Queue still polling')
        segments.extend([polls, probes, waits, round(mean(r[61] for r in rows)/268.12348, 3)])
    release_rows = play[420:520]
    release_us = round(mean(r[61] for r in release_rows)/268.12348, 3)
    removals = sum((a[5] & ~b[5]).bit_count() for a, b in zip(play[419:519], release_rows))
    return [run, lab, count, settled, *delays, *segments, release_us, removals]


def compare(root):
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'pieces', 'settled', 'table0', 'table1', 'table2', 'table3',
                     'blocked_polls', 'blocked_probes', 'blocked_refusals', 'blocked_us',
                     'settled_polls', 'settled_probes', 'settled_refusals', 'settled_us',
                     'release_us', 'slots_cleared'])
    for run in (2201, 2202, 2205, 2206, 2207, 2208, 2211, 2212, 2216, 2217, 2221):
        for n, lab in enumerate('ABCDUVYZ'):
            writer.writerow(measure(root, run, n, lab))


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
