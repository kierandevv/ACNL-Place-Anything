"""Compare repeated reversals on the EUR WA 48-piece corridor."""
import csv
from pathlib import Path
import sys

from check_cluster_walk import KEY, PREFIX, ROW, check, decode, distance, layout_files, pos
from check_stream_order import devices_match


SINGLE_RUNS = (2504, 2505, 2506, 2507)
HEAP_RUNS = (2508, 2509, 2510, 2511, 2512, 2513, 2514, 2515, 2516, 2517, 2518, 2519, 2520, 2525)
PRESSURE_MIN = {2506: 24, 2507: 28}


def handoff(prev, row, pieces, run):
    if row[60] >> 28:
        raise ValueError('Actor or matrix position mismatch')
    if not row[62] & (1 << 29):
        return False
    new = 1 + (row[62] >> 8 & 255)
    old = row[62] >> 16 & 255
    slot = row[16:48].index(new)
    status = row[62] & 255
    full = status == 8 and prev[9] == 0xffffffff
    pressure = status == 53 and prev[9].bit_count() >= PRESSURE_MIN.get(run, 33)
    before, after = pieces.get(old-1), pieces.get(new-1)
    if (not (full or pressure) or row[9] != prev[9] or not before or not after or
            old == new or prev[16+slot] != old or before[0] != 0x2d42 or
            after[0] != before[0] or before[3:] != after[3:]):
        raise ValueError('Unexpected cushion transfer')
    return True


def removal_stats(play, start, stop):
    count = fragmented = grew = recovered = consecutive = freed = larger = 0
    for t in range(start, stop):
        r = play[t]
        if not r[62] >> 31:
            if r[14] or r[15]:
                raise ValueError('Unexpected pool or heap sample')
            continue
        prior, following = play[t-1], play[t+1]
        victim = ((r[62] >> 16) & 255)-1
        live = r[6] | r[8] << 32
        previous = prior[6] | prior[8] << 32
        if victim < 0 or previous ^ live != 1 << victim or live & (1 << victim):
            raise ValueError('Unexpected retirement')
        before, after = r[63], r[4] & 0xffffff
        if (not 0 < before <= r[14] or before != after or r[14] != r[15] or after != r[61]):
            raise ValueError('Recheck synchronous model heap changes')
        if r[62] & 255 != 53:
            continue
        if before >= 96000:
            raise ValueError('Unexpected model refusal')
        count += 1
        fragmented += r[14] >= 96000
        grew += following[61] > after
        recovered += following[61] >= 96000
        if following[62] >> 31:
            consecutive += 1
            freed += following[14] > r[15]
            larger += following[63] > after
    return [count, fragmented, grew, recovered, consecutive, freed, larger]


def measure(root, run, n, lab):
    timed = run in (2526, 2528)
    single = timed or run in SINGLE_RUNS or run in HEAP_RUNS
    # Reuse the layout, inventory, checksum and active set checks. The
    # original ten endpoint positions don't apply to this shorter route.
    check(root, run, n, lab)
    files = layout_files(root/f'open2269{lab}')
    pieces = decode(files[f'{PREFIX}-0.bin'], KEY, 0)[1]
    trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    play = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] != 0xffffffff]
    pressure = 128 if run in (2442, 2443) else 148
    if single:
        if len(play) < 4300 or (not timed and run not in HEAP_RUNS and any(r[14] or r[15] for r in play)):
            raise ValueError('Expected single pool with no test allocation')
    elif (len(play) < 4300 or any(r[14] != pressure*1024 or r[63] < 128*1024 for r in play[70:])
            or any(r[15] != (256 if pressure == 128 else 240)*1024 for r in play[1260:4300])):
        raise ValueError('Incomplete pressure route')
    yield from turn_metrics(run, n, lab, play, pieces, single)


def turn_metrics(run, n, lab, play, pieces, single=False):
    stops = full_stops = 0
    for leg in range(12):
        limit = 155 if run < 2440 else 180
        row = play[1260+190*leg+180]
        full_stops += row[9].bit_count() == 32
        x, _ = pos(row)
        right = (leg+n) % 2
        for t in range(190):
            sample = play[1260+190*leg+t]
            px, _ = pos(sample)
            walk = t < limit and (px < 1460 if right else px > 1210)
            stick = (0x10000000 if right else 0x20000000) if walk else 0
            if sample[4] & 0x30000000 != stick:
                raise ValueError('Unexpected approach input')
        if (x >= 1460 if right else x <= 1210) and devices_match(row, 0xfff, pieces):
            stops += 1
    if run in (2447, 2448, 2453) and pos(play[3535]) != (1344, 912):
        raise ValueError('Missing central reposition')
    for t in range(3540, 4100):
        right = ((t-3540)//14+n) % 2
        if play[t][4] & 0x30000000 != (0x10000000 if right else 0x20000000):
            raise ValueError('Unexpected stick direction')
    if not single and run >= 2440 and stops != 12:
        raise ValueError(f'Incomplete turn targets R{run} {lab}: {stops}')
    for phase, start, end in [('cross', 70, 1260), ('turn', 1260, 3540),
                              ('rapid', 3540, 4100), ('rest', 4150, 4300)]:
        gaps = [0]*5
        removed = 0
        last = play[start-1][6] | play[start-1][8] << 32
        rows = play[start:end]
        for r in rows:
            x, z = pos(r)
            drawn = r[10] | r[11] << 32
            live = r[6] | r[8] << 32
            removed += (last & ~live).bit_count()
            last = live
            for i, p in pieces.items():
                d = distance(p, int(x//32), int(z//32))
                if d < len(gaps) and not drawn & (1 << i):
                    gaps[d] += 1
                    if run == 2453 and d <= 2 and not (
                            d == 2 and n % 2 and i == 25 and r[3] in (3552, 3553)):
                        raise ValueError(f'New near gap after jump {lab} at {r[3]}')
        refused = sum((r[62] & 255) == 53 for r in rows)
        if run in (2441, 2443, 2453, 2454) and (
                refused or any(gaps[:2]) or (phase == 'rest' and removed)
                or (gaps[2] and not (run == 2453 and phase == 'rapid'))):
            raise ValueError(f'Unstable crossing R{run} {lab} {phase}')
        result = [run, lab, phase, stops if phase == 'turn' else '',
               min(r[9].bit_count() for r in rows), removed, refused, *gaps]
        if single:
            transfers = sum(handoff(play[t-1], play[t], pieces, run) for t in range(start, end))
            if (run == 2504 or run in HEAP_RUNS) and transfers:
                raise ValueError('Transfer in control')
            result.extend([transfers, sum(r[9].bit_count() < 16 for r in rows),
                           full_stops if phase == 'turn' else ''])
        if run in HEAP_RUNS:
            result.extend(removal_stats(play, start, end))
        yield result


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    header = ['run', 'profile', 'phase', 'matched', 'minimum', 'removals',
              'model_refusals', 'gap0', 'gap1', 'gap2', 'gap3', 'gap4']
    heap = sys.argv[2:] == ['--heap']
    single = heap or sys.argv[2:] == ['--single']
    if single:
        header.extend(['transfers', 'under16', 'full_stops'])
    if heap:
        header.extend(['model_removals', 'fragmented', 'grew', 'recovered',
                       'consecutive', 'more_free', 'larger_opening'])
    writer.writerow(header)
    runs = SINGLE_RUNS if single else (2427, 2429, 2430, 2440, 2441, 2442, 2443, 2447, 2448, 2453, 2454)
    for run in (HEAP_RUNS if heap else runs):
        for n, lab in enumerate('ABCDUVYZ'):
            writer.writerows(measure(Path(sys.argv[1]), run, n, lab))
