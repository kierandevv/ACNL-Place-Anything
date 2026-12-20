"""Check 48 saved lanterns streaming through a 32-slot single-point build."""
import argparse
from pathlib import Path
import struct

from check_lantern_cluster import PREFIX, ROW, crc32c, layout_files, point, seal, verify_recovery


def fixture(root, bits):
    data = bytearray((root/'tall2757D/garden_plus.dat').read_bytes())
    files = layout_files(root/'tall2757D')
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        layout[12:1812] = bytes(1800)
        for k in range(48):
            x, z = (39, 40, 42, 43)[k%4], 21+2*(k//4)
            item = 0x2c17
            power = 8 if bits & (1 << (k%2)) else 4
            struct.pack_into('<I', data, 0x9390+4*k, item)
            struct.pack_into('<I6B', layout, 12+10*k, item, x, z, power, k%16, k, 112)
        files[name] = layout
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    return seal(data, files)


def cleared(root, bits):
    data, files = fixture(root, bits)
    data = bytearray(data)
    for x, z, item in ((42, 33, 0xcc), (43, 43, 0x7d)):
        acre = (z//16-1)*5+x//16-1
        offset = 0x534d8+4*(acre*256+z%16*16+x%16)
        if struct.unpack_from('<I', data, offset)[0] != item:
            raise ValueError('Unexpected obstruction')
        struct.pack_into('<I', data, offset, 0x7ffe)
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    return data, files


def mask(row, index):
    return row[index] | row[index+1] << 32


def check(root, bits, run=2889):
    lab = 'ABCD'[bits]
    seed = root/(f'churn{run}'+'UVYZ'[bits])
    make = fixture if run == 2889 else cleared
    verify_recovery(root, run, lab, seed, *make(root, bits), count=48)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 4200]
    if [r[3] for r in rows] != list(range(4200)):
        raise ValueError(f'{path} incomplete route')
    if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
        raise ValueError(f'{path} unmapped memory access')
    expected = bits*0x555555555555
    seen = removed = 0
    blocked = ((1 << 26) | (1 << 47)) if run == 2889 else 0
    eligible = ((1 << 48)-1) ^ blocked
    counts, blocks = [], []
    for t in range(70, 4200):
        r, prev = rows[t], rows[t-1]
        x, _, z = point(r, 5)
        south = (bits+t//420)%2 == 0
        if (r[:3] != (bits+4, rows[0][1]+t, 0) or int(x//32) != 41
                or (t%420 == 390 and not (z >= 1366 if south else z <= 730))):
            raise ValueError(f'{path} movement at {t}')
        live, actors, drawn, on, shade, ready = [mask(r, k) for k in (10, 17, 19, 21, 23, 25)]
        if (live != actors or live.bit_count() != r[12].bit_count() or r[29]
                or drawn & ~live or ready & ~live or live >> 48):
            raise ValueError(f'{path} inconsistent registry at {t}')
        seen |= drawn
        removed += (mask(prev, 10) & ~live).bit_count()
        counts.append(live.bit_count())
        if t%60 == 0:
            blocks.append(r[58:61])
        if (r[15] or r[63]-prev[63] != 1 or r[62]-prev[62] != bool(bits)
                or not r[8] or r[32] != bool(bits) or live & blocked):
            raise ValueError(f'{path} lookup, palette or point at {t}')
        if bits:
            px, py, pz = point(r, 33)
            if (py != 136 or abs(px-x) > 66 or abs(pz-z) > 64 or point(r, 36)[0] != 100
                    or any(abs(v-.8) > 1e-6 for v in point(r, 38))):
                raise ValueError(f'{path} point position or colour at {t}')
        elif point(r, 36)[0]:
            raise ValueError(f'{path} residual light at {t}')
        if ready & ((on ^ expected) | (shade ^ expected)):
            raise ValueError(f'{path} ready switch or shade at {t}')
        for k in range(48):
            if eligible & ~drawn & (1 << k) and abs(int(z//32)-21-2*(k//4)) <= 3:
                raise ValueError(f'{path} missing nearby lantern {k} at {t}')
    # Compare the same phase on return to each end of the corridor.
    stops = [r[58:61] for r in rows[360::420]]
    if any(r != stops[i%2] for i, r in enumerate(stops)):
        raise ValueError(f'{path} free blocks changed on repeat crossings {stops}')
    linear, changes, errors, visits, probes, fetches, passes = (
        rows[-1][k]-rows[69][k] for k in (13, 14, 15, 16, 61, 62, 63))
    if (seen != eligible or max(counts) != 32 or removed < 100 or not changes
            or errors or not 0 < visits <= probes < linear or not all(map(all, blocks))):
        raise ValueError(f'{path} replacement or memory coverage')
    print(run, lab, seen.bit_count(), removed, min(counts), max(counts), changes,
          visits, probes, linear, fetches, passes, tuple(map(min, zip(*blocks))))
    return visits, probes, linear, removed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    print('run lab seen removals min max hint-changes visits probes linear palette passes min-blocks')
    samples = [check(args.root, bits, run) for run in (2889, 2890) for bits in range(4)]
    visits, probes, linear, removed = map(sum, zip(*samples))
    print('total visits', visits, 'probes', probes, 'linear', linear, 'removals', removed)


if __name__ == '__main__':
    main()
