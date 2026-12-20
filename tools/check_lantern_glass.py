"""Separate ambient and neighbour lighting on the private three-lamp table."""
import argparse
from pathlib import Path
import struct

from check_table_reach import room
from check_table_lights import PREFIX, ROW, crc32c, marked_frames, point, seal, verify_recovery


def fixture(root, bits):
    data, files = room(root, bits & 2)
    data = bytearray(data)
    if not bits & 1:
        data[0x5d95a+16] &= 0x7f
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        layout[12+10*44+6] = 8 if bits & 1 else 4
        files[name] = layout
    return seal(data, files)


def capture(root, run, index, ffmpeg):
    bits, lab = index%4, 'ABCDUVYZ'[index]
    indoor = index < 4
    directory = root/f'azdense{lab}'
    verify_recovery(root, run, lab, root/f'glass2882{lab}', *fixture(root, bits), count=4)
    path = directory/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1000]
    if [r[3] for r in rows] != list(range(1000)):
        raise ValueError(f'{path} incomplete trace')
    edges = [t for t in range(200, 410) if rows[t][44] != rows[t-1][44]]
    if edges != ([] if run == 2882 else [253, 303]):
        raise ValueError(f'{path} camera setup {edges}')
    states = []
    for t, r in enumerate(rows[410:], 410):
        if r[:3] != (index, rows[0][1]+t, 3 if indoor else 0):
            raise ValueError(f'{path} scene at {t}')
        for i, x, z, power in ((20, 240, 304, 653 <= t < 853),
                               (40, 272, 304, bits >> 1), (50, 240, 272, bits & 1)):
            position = (x, 24, z) if indoor else (x+1056, 136, z+640)
            if not r[i] or point(r, i+1) != position or r[i+4:i+7] != (power, power, 2):
                raise ValueError(f'{path} lamp {i} at {t}')
        if t < 510 and (r[30:32] != (6, 12) or any(r[58:61])):
            raise ValueError(f'{path} pose or lantern material at {t}')
        target, current, submitted = point(r, 58)
        fade = max(0, min(5, t-652, 857-t))/5
        reach = 652 <= t < 655 or 852 <= t < 855
        if (target != (653 <= t < 853) or abs(current-fade) > 1e-6
                or submitted != current or r[31] != (159 if reach else 12)):
            raise ValueError(f'{path} material or clip at {t}')
        states.append((r[31], r[57] & 255, *r[58:61], r[62], r[63] & 255))
    levels = []
    for t, f in marked_frames(directory/f'turn{run}.mkv', ffmpeg, range(410, 510)):
        if indoor:
            glass = f[106:112, 137:146]
        elif run == 2882:
            glass = f[128:134, 134:143]
        else:
            glass = f[37:43, 129:138]
        levels.append(glass.mean(axis=(0, 1)))
    rgb = sum(levels)/len(levels)
    print(run, lab, *(round(v, 1) for v in rgb), round(rgb.mean(), 2))
    return states, rgb

def check(root, run, ffmpeg):
    profiles = [capture(root, run, i, ffmpeg) for i in range(8)]
    for i in range(4):
        a, b = profiles[i][0], profiles[i+4][0]
        if a != b:
            raise ValueError(f'{run} pair {i} mismatches at {[t+410 for t,(x,y) in enumerate(zip(a,b)) if x!=y][:10]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for run in (2882, 2883, 2884):
        check(args.root, run, args.ffmpeg)


if __name__ == '__main__':
    main()
