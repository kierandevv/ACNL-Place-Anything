"""Check EUR WA secondary model heap trials and the constrained-stage control."""
import csv
from pathlib import Path
import sys

from check_cluster_walk import ROW
from check_door_approaches import check as check_house
from check_stream_order import compare
from check_stream_reuse import FIELDS


def samples(root, run, lab):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    return [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] != 0xffffffff]


def walk(root, run, n, lab):
    result = compare(root, run, n, lab)
    play = samples(root, run, lab)[:4200]
    first = next((i for i, r in enumerate(play) if r[60] & (1 << 20)), len(play))
    stage = [r[63] for r in play[first:]]
    if run in (2358, 2367):
        if any(r[14] != 128*1024 for r in play[70:]):
            raise ValueError('Missing test allocation')
        if not 392*1024 <= play[first-1][63] < 512*1024:
            raise ValueError('Stage outside fallback range')
        if any(r[15] != (256*1024 if i >= first else 0) for i, r in enumerate(play)):
            raise ValueError('Unexpected model heap size')
    if run == 2367:
        if stage:
            raise ValueError('Control allocated an extra heap')
        return result+[-1, 0, min(r[63] for r in play[70:])]
    threshold = 128*1024 if run == 2354 else 96000
    if (not stage or first == 0 or play[first][61] >= threshold
            or min(stage) < 128*1024 or any(not r[60] & (1 << 20) for r in play[first:])
            or not any(r[60] & (1 << 21) for r in play[first:])):
        raise ValueError(f'Unexpected pool activation R{run} {lab}')
    if run == 2358:
        stats = dict(zip(FIELDS+['missed'], result))
        if (stats['seen'] != 48 or stats['missed'] or stats['model_refusals']
                or stats['gap0'] or stats['gap1']):
            raise ValueError(f'Incomplete fallback route {lab}')
    return result+[first, play[first][61], min(stage)]


def house(root, n, lab, run=2362):
    rows = samples(root, run, lab)
    for visit_info in check_house(root, run, n, lab):
        visit = visit_info[2]
        play = [r for r in rows if r[3] >> 16 == visit][:520]
        if visit_info[4] != 32 or any(not r[61] >> 31 for r in play[100:]):
            raise ValueError(f'Incomplete house approach {lab} {visit}')
        sizes = [(r[61] >> 20) & 1023 for r in play]
        if sorted(sizes) != sizes or set(sizes) - {0, 256}:
            raise ValueError('Unexpected allocation change')
        if run == 2412 and sizes[-1] != (256 if lab in 'DUYZ' else 0):
            raise ValueError(f'Allocation changed from R2362 {lab} visit {visit}')
        stage = min(r[61] & 0xfffff for r in play[100:])
        if stage < 128*1024:
            raise ValueError('Stage reserve lost')
        yield visit_info[:7]+[sizes[-1], stage, visit_info[-1]]


if __name__ == '__main__':
    root = Path(sys.argv[1])
    writer = csv.writer(sys.stdout, lineterminator='\n')
    if '--house' in sys.argv:
        writer.writerow(['run', 'profile', 'visit', 'end_x', 'ready', 'model_refusals',
                         'pressure_evictions', 'extra_kib', 'min_stage', 'min_structure'])
        for run in (2362, 2412):
            for n, lab in enumerate('ABCDUVYZ'):
                writer.writerows(house(root, n, lab, run))
    else:
        writer.writerow(FIELDS+['missed', 'latest_settle', 'below16', 'longest_below16',
                               'activation', 'primary_at_activation', 'min_stage'])
        for run in (2352, 2353, 2354, 2358, 2367):
            for n, lab in enumerate('ABCDUVYZ'):
                writer.writerow(walk(root, run, n, lab))
