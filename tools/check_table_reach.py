"""Compare the indoor ranch table and the same three lamps in town."""
import argparse
from pathlib import Path
import struct

from check_table_lights import marked_frames, ROW, crc32c, pair, point, verify_recovery


def room(root, bits):
    data, files = pair(root, bits, True)
    data = bytearray(data)
    data[0x5d93a:0x5d97a] = bytes(64)
    data[0x5d97a:0x5dc0a] = struct.pack('<I', 0x7ffe)*164
    struct.pack_into('<I', data, 0x5d97a+44*4, 0x29f0)
    for i, item, lit in ((27, 0x29e6, 1), (35, 0x2c17, bits & 1), (36, 0x2c7e, bits & 2)):
        struct.pack_into('<I', data, 0x5db0a+i*4, item)
        k = 16*(i//8+5)+i%8+4
        if lit:
            data[0x5d95a+k//8] |= 1 << (k%8)
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    return data, files


def read(root, run, bits, inside, count):
    lab = ('UVYZ' if run == 2879 else 'ABCD')[bits]
    seed = 'room2877'+'ABCD'[bits] if inside else 'trio2861'+'UVYZ'[bits]
    fixture = room(root, bits) if inside else pair(root, bits, True)
    verify_recovery(root, run, lab, root/seed, *fixture, count=4)
    trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < count]
    if [r[3] for r in rows] != list(range(count)):
        raise ValueError(f'{trace} incomplete recording')
    for t, r in enumerate(rows[200:], 200):
        if r[:3] != (bits if inside else bits+4, rows[0][1]+t, 3 if inside else 0):
            raise ValueError(f'{trace} lost scene at {t}')
        if inside and (run != 2877 or t < 1524):
            for i, x, z in ((10, 256, 288), (20, 240, 304), (40, 272, 304), (50, 240, 272)):
                if not r[i] or point(r, i+1) != (x, 0 if i == 10 else 24, z):
                    raise ValueError(f'{trace} room placement at {t}')
    return rows


def compare(root, bits, durations):
    limit = 1720 if durations else 1600
    room_run = 2879 if durations else 2877
    field_run = (2881 if bits == 0 else 2880) if durations else 2878
    house = read(root, room_run, bits, True, limit)
    town = read(root, field_run, bits, False, limit)
    if durations:
        presses = [(250+40*i, i%18+1, 44 if i < 18 else 24) for i in range(36)]
    else:
        presses = [(260+150*p+(8+p%4)*i, 2, 24 if p>=4 and i%2 else 44)
                   for p in range(8) for i in range(10)]
        old = read(root, 2876, bits, False, limit)
        differences = [t for t in range(200, 1500) if old[t][31] != house[t][31]]
        if differences != [start+j for start, _, _ in presses for j in (5, 6, 7)]:
            raise ValueError('Unexpected old reach baseline')
    expected = [(start+max(2, length)+1, k) for start, length, k in presses if length < 18]
    edges = []
    for t in range(200, limit):
        a, b = house[t], town[t]
        fields = (4, 24, 25, 26, 31, 44, 45, 46, 54, 55) if durations else (4, 24, 25, 26, 31, 44)
        if any(a[k] != b[k] for k in fields):
            raise ValueError(f'{field_run} {bits} input, state or clip at {t}')
        if (a[30] == 6) != (b[30] == 6) and (durations or t < 1500):
            raise ValueError(f'{field_run} {bits} return to standing at {t}')
        if t < (limit if durations else 1500):
            for k in (24, 44):
                if a[k] != house[t-1][k]:
                    edges.append((t, k))
        elif a[31] != (166 if 1522 <= t < 1552 else 12) or bool(a[20]) != (t < 1531) or bool(b[20]) != bool(a[20]):
            raise ValueError(f'{field_run} {bits} pickup at {t}')
    if edges != expected:
        raise ValueError(f'{field_run} {bits} switch edges {edges}')
    print(room_run, field_run, bits, len(presses), 'inputs', len(edges), 'contacts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for durations in (False, True):
        for bits in range(4):
            compare(args.root, bits, durations)
    for run in (2877, 2878):
        for bits, lab in enumerate('ABCD'):
            levels = []
            movie = args.root/f'azdense{lab}/turn{run}.mkv'
            for _, frame in marked_frames(movie, args.ffmpeg, range(410, 510)):
                glass = frame[106:112, 137:146] if run == 2877 else frame[60:65, 127:135]
                levels.append(glass.mean())
            print(run, lab, 'lantern', round(min(levels), 2), round(max(levels), 2))
            if (bits & 1 and min(levels) < 248) or (not bits & 1 and max(levels) >= 248):
                raise ValueError(f'{movie} lantern contrast changed')


if __name__ == '__main__':
    main()
