"""Compare single-pool walking order against the R2302 stop records and devices."""
import csv
from itertools import groupby
from pathlib import Path
import sys

from check_cluster_walk import KEY, PREFIX, ROW, decode, layout_files, pos
from check_stream_reuse import FIELDS, measure


def stop_matches(row, east, pieces):
    # R2302 converged to the same sets on all eight profiles. Match the
    # actual records at 30 matrix updates, regardless of allocation order.
    expected = 0xf0f0e739cfff if east else 0x0f0f18c63335
    x, _ = pos(row)
    if not (x > 1580 if east else x < 900):
        return False
    if (row[6] | row[8] << 32) != expected or (row[12] | row[13] << 32) != expected:
        return False
    return devices_match(row, expected, pieces)


def devices_match(row, expected, pieces):
    """Check loaded tables, paired native links and individual device power."""
    if row[12] & expected & 0xfff != expected & 0xfff:
        return False
    links = set()
    for table in range(4):
        if not expected & (1 << table):
            continue
        if row[48+table] & 0xffff != 0xffff:
            return False
        first = 4 + 2*table
        link = row[48+first] & 0xffff
        if link >= 38 or link in links:
            return False
        links.add(link)
        for item in (first, first+1):
            # Native byte at +834 is one for on. Saved power 1/2 means off/on.
            if row[48+item] != link | ((pieces[item][4]-1) << 16):
                return False
    return True


def compare(root, run, n, lab):
    result = measure(root, run, n, lab)
    files = layout_files(root/f'open2269{lab}')
    pieces = decode(files[f'{PREFIX}-0.bin'], KEY, 0)[1]
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    play = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 4200]
    # Count only a continuous match through the checkpoint. A brief match
    # while an actor is about to disappear must not count as settling.
    settled = []
    for i in range(10):
        east = (i+n) % 2 == 0
        t = 390
        while t >= 70 and stop_matches(play[420*i+t], east, pieces):
            t -= 1
        settled.append(t+1)
    dips = [sum(1 for _ in rows) for low, rows in
            groupby(play[70:], lambda r: r[9].bit_count() < 16) if low]
    return result+[settled.count(391), max(settled), sum(dips), max(dips, default=0)]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(FIELDS+['missed', 'latest_settle', 'below16', 'longest_below16'])
    for run in (2302, 2336, 2337, 2338, 2342, 2343, 2344, 2348):
        for index, profile in enumerate('ABCDUVYZ'):
            writer.writerow(compare(Path(sys.argv[1]), run, index, profile))
