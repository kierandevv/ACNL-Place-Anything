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


def swapped(root, bits):
    data, files = fixture(root, bits)
    data = bytearray(data)
    for cell, item in ((27, 0x2c7e), (36, 0x29e6)):
        struct.pack_into('<I', data, 0x5db0a+cell*4, item)
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        rear = 12+10*44+4
        side = rear+10
        layout[rear:rear+3], layout[side:side+3] = layout[side:side+3], layout[rear:rear+3]
        files[name] = layout
    return seal(data, files)


def trees(root, index):
    data, files = fixture(root, 0)
    data = bytearray(data)
    x, z = ((40, 27), (39, 29), (42, 29), (39, 28))[index]
    offset = 0x534d8+4*(256+(z-16)*16+x%16)
    if struct.unpack_from('<I', data, offset)[0] != 0x7ffe:
        raise ValueError('Expected an empty tree site')
    struct.pack_into('<I', data, offset, 0x79)
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    return data, files


def capture(root, run, index, ffmpeg):
    bits, lab = index%4, 'ABCDUVYZ'[index]
    indoor = index < 4
    directory = root/f'azdense{lab}'
    if run == 2886:
        seed, saved = 'tree2886', trees(root, bits)
        bits = 0
    elif run == 2885:
        seed, saved = 'swap2885', swapped(root, bits)
    else:
        seed, saved = 'glass2882', fixture(root, bits)
    verify_recovery(root, run, lab, root/f'{seed}{lab}', *saved, count=4)
    side, rear = (50, 40) if run == 2885 else (40, 50)
    path = directory/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1000]
    if [r[3] for r in rows] != list(range(1000)):
        raise ValueError(f'{path} incomplete trace')
    edges = [t for t in range(200, 410) if rows[t][side+4] != rows[t-1][side+4]]
    if edges != ([] if run == 2882 else [253, 303]):
        raise ValueError(f'{path} camera setup {edges}')
    states = []
    for t, r in enumerate(rows[410:], 410):
        if r[:3] != (index, rows[0][1]+t, 3 if indoor else 0):
            raise ValueError(f'{path} scene at {t}')
        for i, x, z, power in ((20, 240, 304, 653 <= t < 853),
                               (side, 272, 304, bits >> 1), (rear, 240, 272, bits & 1)):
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
    if run == 2886:
        return [capture(root, run, i, ffmpeg) for i in range(4, 8)]
    profiles = [capture(root, run, i, ffmpeg) for i in range(8)]
    for i in range(4):
        a, b = profiles[i][0], profiles[i+4][0]
        if a != b:
            raise ValueError(f'{run} pair {i} mismatches at {[t+410 for t,(x,y) in enumerate(zip(a,b)) if x!=y][:10]}')

    return profiles


def compare(results):
    # Bits describe position. Compare the same indoor model across its
    # two positions, then the same outdoor position across both models.
    def mean(run, i):
        return results[run][i][1].mean()

    for i, swapped_index in enumerate((0, 2, 1, 3)):
        if abs(mean(2883, i)-mean(2885, swapped_index)) > 1:
            raise ValueError('Room lighting changed after exchanging lamps')
        if abs(mean(2883, i+4)-mean(2885, i+4)) > 1:
            raise ValueError('Outdoor glass changed with lamp colour')
        if results[2884][4][0] != results[2886][i][0]:
            raise ValueError('Cedar route altered switch timing')
        if abs(mean(2884, 4)-mean(2886, i)) > 1:
            raise ValueError('Cedar route changed glass brightness')
    for run in (2883, 2885):
        side = mean(run, 6)-mean(run, 4)
        rear = mean(run, 5)-mean(run, 4)
        if not (8 < side < 11 and abs(rear) < 1):
            raise ValueError(f'{run} unexpected side or rear response')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    compare({run: check(args.root, run, args.ffmpeg) for run in range(2882, 2887)})


if __name__ == '__main__':
    main()
