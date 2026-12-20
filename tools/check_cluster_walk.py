"""Compare walking through overlapping 48-piece layouts on EUR WA Azahar."""
import csv
from pathlib import Path
import struct
import sys

from check_layout import (check_buildings, check_town, crc32c, decode,
                          fingerprint, pending_candidate, resident_key)
from check_pickup_interruptions import KEY, PREFIX, ROW, inventories, layout_files


def extend(data, files):
    data = bytearray(data)
    files = files.copy()
    for j in range(16):
        off = 0x9390+4*(32+j)
        if struct.unpack_from('<I', data, off)[0] != 0x7ffe:
            raise ValueError('Dresser slot occupied')
        struct.pack_into('<I', data, off, 0x2d42)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        buf = bytearray(files[name])
        for j in range(16):
            x = (33, 34, 35, 36, 47, 48, 49, 50)[j%8]
            z = 27 if j < 8 else 29
            struct.pack_into('<I6B', buf, 12+10*(32+j), 0x2d42, x, z, 0, j, 32+j, 112)
        struct.pack_into('<I', buf, 1812, fingerprint(buf[:1812]))
        files[name] = bytes(buf)
    buf = bytearray(files[f'{PREFIX}-0.bin']+data[0xa0:0xa4]+data[0x6c28:0x6c2c])
    files[f'{PREFIX}.pending'] = bytes(buf)+struct.pack('<I', fingerprint(buf))
    return bytes(data), files


def cleared(data):
    data = bytearray(data)
    for x, z in ((45, 28), (48, 27), (48, 29), (49, 29)):
        offset = 0x534d8+4*((x-16)//16*256+(z-16)*16+x%16)
        struct.pack_into('<I', data, offset, 0x7ffe)
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    return bytes(data)


def pos(row):
    return struct.unpack('<ff', struct.pack('<II', row[5], row[7]))


def distance(record, x, z):
    item, a, b = record[:3]
    span = int(item == 0x29f0)
    return max(a-x, b-z, x-a-span, z-b-span, 0)


def check_recovery(root, run, lab):
    folder = root/f'dense2203{lab}'
    data, files = extend((folder/'garden_plus.dat').read_bytes(), layout_files(folder))
    if run != 2268:
        data = cleared(data)
    seed = root/(f'stride2268{lab}' if run == 2268 else f'open2269{lab}')
    return verify_recovery(root, run, lab, seed, data, files)


def verify_recovery(root, run, lab, seed, data, files, *, count=48):
    if data != (seed/'garden_plus.dat').read_bytes() or files != layout_files(seed):
        raise ValueError('Fixture mismatch')
    post = root/f'mount{run}{lab}/post'
    after = (post/'garden_plus.dat').read_bytes()
    check_town(after)
    check_buildings(after)
    inv = inventories(after)
    if inv != inventories(data) or resident_key(after, 1) != KEY:
        raise ValueError('Inventory mismatch')
    actual = layout_files(post)
    pending = f'{PREFIX}.pending'
    journal = actual.pop(pending)
    prev = files[pending]
    layouts = {k: v for k, v in files.items() if k != pending}
    stamp = tuple(struct.unpack_from('<I', after, i)[0] for i in (0xa0, 0x6c28))
    records = decode(files[f'{PREFIX}-0.bin'], KEY, 0)[1]
    candidate = pending_candidate(journal, KEY, stamp, inv['Player 1 dresser'], 41)
    if (actual != layouts or len(records) != count or journal[:1816] != prev[:1816]
            or not candidate or candidate[:2] != (42, records)):
        raise ValueError('Recovery mismatch')
    return records


def check(root, run, n, lab):
    records = check_recovery(root, run, lab)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != 6000 or len(play) < 4200 or rows[-1][2] != 0
            or any(r[:2] != (n, i) for i, r in enumerate(rows))
            or any(r[2:4] != (0, i) for i, r in enumerate(play))):
        raise ValueError('Incomplete walk')
    gaps = [0]*4
    evictions = pressure = swaps = peak = 0
    reached = 0
    pool_at = -1
    seen = 0
    last = 0
    for t, r in enumerate(play[:4200]):
        mask = r[6] | r[8] << 32
        drawn = r[10] | r[11] << 32
        ready = r[12] | r[13] << 32
        slots = r[16:48]
        if run == 2281 and r[60] & (1 << 20) and pool_at == -1:
            pool_at = t
        if (mask.bit_count() != r[9].bit_count() or r[60] >> 31
                or drawn & ~mask or ready & ~drawn
                or sum(1 << (j-1) for j in slots if j) != mask
                or any(bool(j) != bool(r[9] & (1 << i)) for i, j in enumerate(slots))):
            raise ValueError(f'Actor mismatch {lab} at {t}')
        if any(mask & (1 << i) and not mask & (1 << ((i-4)//2)) for i in range(4, 12)):
            raise ValueError('Child without support')
        peak = max(peak, mask.bit_count())
        seen |= drawn
        swaps += (last & ~mask).bit_count()
        last = mask
        evictions += r[62] >> 31
        pressure += (r[62] & 255) == 53
        px, pz = pos(r)
        if t%420 == 390:
            reached += px < 900 if (n+t//420)%2 else px > 1580
        if t < 70:
            continue
        for i, record in records.items():
            d = distance(record, int(px//32), int(pz//32))
            if d < len(gaps) and not drawn & (1 << i):
                gaps[d] += 1
    return [run, lab, reached, peak, seen.bit_count(), swaps, evictions, pressure, *gaps, pool_at]


def main(root):
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['run', 'profile', 'endpoints', 'peak', 'seen', 'removals', 'evictions',
                     'model_refusals', 'gap0', 'gap1', 'gap2', 'gap3', 'pool_at'])
    for run in (2268, 2269, 2272, 2273, 2276, 2277, 2281):
        for n, lab in enumerate('ABCDUVYZ'):
            result = check(root, run, n, lab)
            if run >= 2272 and (result[2:5] != [10, 32, 48] or result[8]):
                raise ValueError(f'Incomplete route or missing actor on player tile {run} {lab}')
            writer.writerow(result)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
