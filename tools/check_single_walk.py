"""Measure single-pool streaming trials on the 48-piece walking route."""
import csv
from pathlib import Path
import sys

from check_cluster_walk import ROW, check


def measure(root, run, n, lab):
    result = check(root, run, n, lab)
    if result[2] != 10 or result[8]:
        raise ValueError(f'Incomplete walk or missing actor on player tile R{run} {lab}')
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    play = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] != 0xffffffff][:4200]
    waits = sum((r[62] & 255) == 200 or bool(r[62] & (1 << 30)) for r in play)
    minimum = min(r[9].bit_count() for r in play[70:])
    stops = [r[9].bit_count() for r in play[390::420]]
    east = stops[n%2::2]
    west = stops[1-n%2::2]
    return result[:-1]+[waits, minimum, min(west), min(east), east.count(32)]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'endpoints', 'peak', 'seen', 'removals', 'evictions',
                     'model_refusals', 'gap0', 'gap1', 'gap2', 'gap3', 'holds', 'min_active',
                     'min_west', 'min_east', 'full_east'])
    for run in (2272, 2273, 2284, 2285, 2288, 2289, 2292, 2293, 2297, 2298, 2302):
        for n, lab in enumerate('ABCDUVYZ'):
            result = measure(Path(sys.argv[1]), run, n, lab)
            if run == 2302 and (result[3:5] != [32, 48] or result[-3:] != [22, 32, 5]):
                raise ValueError(f'Incomplete final coverage {lab}')
            writer.writerow(result)
