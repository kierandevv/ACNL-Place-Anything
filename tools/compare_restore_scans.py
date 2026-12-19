"""Compare floor-only villager scans with the original restore on saved panel rows."""
import argparse
from pathlib import Path

from compare_extra_pool import METHOD, check_building_run
from compare_mount_recovery import snapshot
from compare_turn_pickup import read


def approaches(rows, expected, profile):
    scans = waits = 0
    for n in range(16):
        part = rows[n*600:(n+1)*600]
        start = waits
        previous = scans
        occupied = expected == 16 and profile == '1' and n == 3
        contacts = []
        for t, r in enumerate(part):
            if r[0] != METHOD or r[3] != 32 or any(r[8:11]):
                raise ValueError(f'Unexpected layout or restore decision at {r[1]}')
            if r[12:14] != ((1328, 976) if t < 400 else (2096, 2144)):
                raise ValueError(f'Wrong player position at {r[1]}')
            if r[2] < scans or r[7] < waits or r[7]-waits > r[2]-scans:
                raise ValueError('Invalid scan counters')
            if r[7] > waits:
                contacts.append((t, r[11], r[15]))
                x, z = r[11] >> 16, r[11] & 65535
                px, pz = (r[15] >> 16)/8, (r[15] & 65535)/8
                if not (x*32-15.5 <= px < x*32+47.5 and z*32-15.5 <= pz < z*32+47.5):
                    raise ValueError(f'Unconfirmed villager obstruction at {r[1]}')
            scans, waits = r[2], r[7]
            pairs = 15 if occupied else 16
            if 320 <= t < 400 and (r[4:7] != (2*pairs, pairs, pairs) or r[14] != (1 << (2*pairs))-1):
                raise ValueError(f'Incomplete panel row at {r[1]}')
            if t >= 540 and (any(r[4:7]) or r[14]):
                raise ValueError(f'Incomplete distance unload at {r[1]}')
        if occupied:
            # Position (1424,1008) is the exact centre of tile (44,31).
            retries = [25, *range(48, 400, 15)]
            if contacts != [(t, 44 << 16 | 31, 1424*8 << 16 | 1008*8) for t in retries]:
                raise ValueError('Missing sustained obstruction evidence')
            if any(r[14].bit_count() > 30 for r in part[:400]):
                raise ValueError('Admitted a pair during obstruction')
        if scans-previous-(waits-start) != expected-int(occupied):
            raise ValueError(f'Unexpected villager scans in cycle {n}')
        ready = next((t for t, r in enumerate(part) if r[4] == 32), None)
        if waits == start and (ready is None or ready > 63):
            raise ValueError(f'Unexpected clear approach timing in cycle {n}')
        yield ready, waits-start


def compare(root):
    for i in '0123':
        initial = root/f'mount1983{i}/post'
        baseline = None
        for run, expected in ((1989, 32), (1990, 16)):
            rows = read(root/f'azdense{i}/user/sdmc/Vapecord/Pa{run}.bin', 9600)
            results = list(approaches(rows, expected, i))
            if baseline is None:
                baseline = rows
            else:
                for n, (_, waits) in enumerate(results):
                    if waits or (n and results[n-1][0] is None):
                        continue
                    for t in range(n*600, (n+1)*600):
                        old, new = baseline[t], rows[t]
                        if old[4:7] != new[4:7] or old[14] != new[14]:
                            raise ValueError(f'Changed ready counts or slots at {t}')
            post = root/f'mount{run}{i}/post'
            check_building_run(root, i, run, initial, post, 1)
            if snapshot(initial) != snapshot(post):
                raise ValueError('Changed pockets, storage or layout')
            print(run, i, 'scans', rows[-1][2], 'waits', rows[-1][7],
                  'ready updates', [t for t, _ in results])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
