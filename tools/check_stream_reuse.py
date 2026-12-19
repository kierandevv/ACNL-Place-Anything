"""Summarize experimental EUR WA handoffs, including failed endpoints."""
import csv
from pathlib import Path
import sys

from check_cluster_walk import ROW, check, pos


def measure(root, run, n, lab):
    route = check(root, run, n, lab)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    play = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 4200]
    transfers = 0
    for i, r in enumerate(play):
        if r[60] >> 28:
            raise ValueError(f'Actor or model mismatch R{run} {lab} {i}')
        if r[62] & (1 << 29):
            new = 1 + (r[62] >> 8 & 255)
            old = r[62] >> 16 & 255
            slot = r[16:48].index(new)
            if not i or not old or old == new or play[i-1][16+slot] != old:
                raise ValueError(f'Invalid handoff R{run} {lab} {i}')
            transfers += 1
    stops = play[390::420]
    east = sum(pos(r)[0] > 1580 and r[9].bit_count() == 32 for r in stops[n%2::2])
    west = sum(pos(r)[0] < 900 and r[9].bit_count() == 22 for r in stops[1-n%2::2])
    return route[:-1]+[transfers, min(r[9].bit_count() for r in play[70:]), east, west]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'endpoints', 'peak', 'seen', 'removals', 'evictions',
                     'model_refusals', 'gap0', 'gap1', 'gap2', 'gap3', 'transfers', 'minimum',
                     'east32', 'west22'])
    for run in (2302, 2306, 2315, 2316, 2317):
        for index, profile in enumerate('ABCDUVYZ'):
            writer.writerow(measure(Path(sys.argv[1]), run, index, profile))
