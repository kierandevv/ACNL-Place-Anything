"""Audit streamed furniture, in-pass registry comparisons and stage headroom."""
import argparse
from math import dist
from pathlib import Path
import struct

from check_registry_churn import PREFIX, ROW, cleared, crc32c, mask, point, seal, verify_recovery


MODELS = (0x2c17, 0x2c7e, 0x2d42, 0x2a28, 0x29e6, 0x2f28, 0x2a77, 0x2ba3)


def mixed(root, bits):
    data, files = cleared(root, bits)
    data = bytearray(data)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        for k in range(48):
            item = MODELS[k%8]
            struct.pack_into('<I', data, 0x9390+4*k, item)
            struct.pack_into('<I', layout, 12+10*k, item)
            if item in (0x2d42, 0x2ba3, 0x2f28):
                layout[18+10*k] = 0
        files[name] = layout
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    return seal(data, files)


def check(root, run, bits):
    lab = ('UVYZ' if run in (2895, 2897, 2912) else 'ABCD')[bits]
    seed = root/('mix2891'+'UVYZ'[bits])
    verify_recovery(root, run, lab, seed, *mixed(root, bits), count=48)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 4200]
    if [r[3] for r in rows] != list(range(4200)):
        raise ValueError(f'{path} incomplete route')
    if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
        raise ValueError(f'{path} unmapped memory access')
    lights = 0x5b5b5b5b5b5b
    expected = 0x555555555555*bits
    seen = removed = 0
    openings, route, counts = [], [], []
    for t in range(70, 4200):
        r, prev = rows[t], rows[t-1]
        x, _, z = point(r, 5)
        south = (bits+t//420)%2 == 0
        if (r[:3] != (bits+4, rows[0][1]+t, 0) or int(x//32) != 41
                or (t%420 == 390 and not (z >= 1366 if south else z <= 730))):
            raise ValueError(f'{path} movement at {t}')
        live, actors, drawn, on, shade, ready = [mask(r, k) for k in (10, 17, 19, 21, 23, 25)]
        if (live != actors or live.bit_count() != r[12].bit_count() or r[29]
                or drawn & ~live or ready & ~live or live >> 48 or r[15]):
            raise ValueError(f'{path} actor or registry mismatch at {t}')
        seen |= drawn
        removed += (mask(prev, 10) & ~live).bit_count()
        counts.append(live.bit_count())
        if t%60 == 0:
            openings.append(r[58:61])
        if (not r[8] or r[32] != bool(bits) or r[63]-prev[63] != 1
                or r[62]-prev[62] != bool(bits) or point(r, 36)[0] != (100 if bits else 0)
                or ready & lights & ((on ^ expected) | (shade ^ expected))):
            raise ValueError(f'{path} lamp power, shade or palette at {t}')
        if t%420 == 390:
            first = 16 if south else 0
            for k in range(first, first+32):
                if not drawn & (1 << k) and abs(int(z//32)-21-2*(k//4)) < 10:
                    raise ValueError(f'{path} missing at stop {k} at {t}')
        for k in range(48):
            if not drawn & (1 << k) and abs(int(z//32)-21-2*(k//4)) <= 3:
                raise ValueError(f'{path} missing nearby piece {k} at {t}')
        if bits:
            rgb = point(r, 38)
            # R2912 repeated the night route in daylight.
            hour = struct.pack('<3I', *r[45:48])[7]
            if run == 2912 and hour != 8:
                raise ValueError(f'{path} unexpected daylight clock at {t}')
            ceiling = .4 if run == 2912 else .8
            if abs(max(rgb)-ceiling) > 1e-5 or min(rgb) < 0 or point(r, 33)[1] != 136:
                raise ValueError(f'{path} invalid light at {t}')
        if r[27] != (0 if run in (2891, 2893) else 148*1024):
            raise ValueError(f'{path} stage control at {t}')
        route.append((r[5:13], r[17:27], r[30:33], r[36:45], r[58:61]))
    budget = {2891: 376, 2892: 240, 2893: 376, 2894: 240, 2895: 248, 2896: 240, 2897: 240, 2912: 240}[run]
    if (seen.bit_count() != 48 or max(counts) != 32 or removed < 100
            or min(b[0] for b in openings) < 128*1024 or not all(map(all, openings))
            or any(r[28] != budget*1024 for r in rows[120:])):
        raise ValueError(f'{path} coverage, stage or secondary heap')
    stops = [r[12].bit_count() for r in rows[390::420]]
    steps = [dist(point(rows[t-1], 33), point(rows[t], 33)) for t in range(70, 4200)]
    linear, changes, visits, probes = (rows[-1][k]-rows[69][k] for k in (13, 14, 16, 61))
    if not changes or not 0 < visits <= probes < linear:
        raise ValueError(f'{path} reference search counts')
    print(run, lab, min(counts), min(stops), stops.count(32), removed, changes, visits, probes,
          linear, round(max(steps), 3), sum(v > 8 for v in steps), tuple(map(min, zip(*openings))))
    if run in (2891, 2892) and bits == 3 and sum(v > 8 for v in steps) != 98:
        raise ValueError(f'{path} unexpected original transition count')
    if run in (2893, 2895, 2896, 2912) and stops != [32]*10:
        raise ValueError(f'{path} failed to refill at an endpoint')
    if run == 2912 and min(counts[30:]) < 31:
        raise ValueError(f'{path} lost multiple active pieces after startup')
    if bits == 3 and run >= 2893 and max(steps) > 8:
        raise ValueError(f'{path} interrupted local handoff')
    return route, visits, probes, linear, removed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    print('run profile minimum min-stop full-stops removals new-slots visits probes linear peak-step over-eight free-blocks')
    for bits in range(4):
        captures = {}
        for run in (*range(2891, 2898), 2912):
            captures[run] = check(args.root, run, bits)
        for old in (2891, 2892):
            if captures[old] != captures[old+2]:
                raise ValueError(f'Unexpected change outside light position {old} {bits}')


if __name__ == '__main__':
    main()
