"""Compare repeated reversals on the EUR WA 48-piece corridor."""
import csv
from pathlib import Path
import sys

from check_cluster_walk import KEY, PREFIX, ROW, check, decode, distance, layout_files, pos
from check_stream_order import devices_match


def measure(root, run, n, lab):
    # Reuse the layout, inventory, checksum and active set checks. The
    # original ten endpoint positions don't apply to this shorter route.
    check(root, run, n, lab)
    files = layout_files(root/f'open2269{lab}')
    pieces = decode(files[f'{PREFIX}-0.bin'], KEY, 0)[1]
    trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    play = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] != 0xffffffff]
    pressure = 128 if run in (2442, 2443) else 148
    if (len(play) < 4300 or any(r[14] != pressure*1024 or r[63] < 128*1024 for r in play[70:])
            or any(r[15] != (256 if pressure == 128 else 240)*1024 for r in play[1260:4300])):
        raise ValueError('Incomplete pressure route')
    stops = 0
    for leg in range(12):
        limit = 155 if run < 2440 else 180
        row = play[1260+190*leg+180]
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
    if run >= 2440 and stops != 12:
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
        yield [run, lab, phase, stops if phase == 'turn' else '',
               min(r[9].bit_count() for r in rows), removed, refused, *gaps]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'phase', 'matched', 'minimum', 'removals',
                     'model_refusals', 'gap0', 'gap1', 'gap2', 'gap3', 'gap4'])
    for run in (2427, 2429, 2430, 2440, 2441, 2442, 2443, 2447, 2448, 2453, 2454):
        for n, lab in enumerate('ABCDUVYZ'):
            writer.writerows(measure(Path(sys.argv[1]), run, n, lab))
