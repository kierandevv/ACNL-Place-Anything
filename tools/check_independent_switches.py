"""Compare the two-point trial with indoor switches at two to four tiles."""
import argparse
from pathlib import Path
import struct

import numpy as np

from check_screen_turns import marked_frames
from check_wall_switches import PREFIX, ROW, crc32c, fixture, point, seal, shade, verify_recovery

ITEMS = (0x2c17, 0x2c7e)
DISTANCE = (3, 2, 4, 4)


def trace(root, run, lab, index, shift):
    # Move the indoor pair south one tile to clear the north wall at four tiles.
    item = ITEMS[index % 2]
    distance = DISTANCE[index]
    data, files = fixture(root, 0, (0x2a77, item))
    data = bytearray(data)
    slot = 46
    base = 65+10*shift
    struct.pack_into('<I', data, 0x5d97a+4*55, 0x7ffe)
    struct.pack_into('<I', data, 0x5d97a+4*(base-10*distance), 0x2a77)
    if shift:
        struct.pack_into('<I', data, 0x5d97a+4*65, 0x7ffe)
        struct.pack_into('<I', data, 0x5d97a+4*base, item)
    data[0x5d93a+21+2*shift-2*distance] = 1
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for bank in (0, 1):
        name = f'{PREFIX}-{bank}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*slot, 0x2a77, 42, 29-distance, 8, slot-32, slot, 112)
        files[name] = layout
    data, files = seal(data, files)
    seed = 6138 if shift else 6136
    verify_recovery(root, run, lab, root/f'far{seed}{lab}', data, files, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{run} {lab} incomplete trace')
    return rows


def read(root, run, lab, index):
    shift = int(run == 6138)
    rows = trace(root, run, lab, index, shift)
    distance = DISTANCE[index]
    item = ITEMS[index % 2]
    n = 'ABCDUVYZ'.index(lab)
    contact = 225
    for t in range(190, 1110):
        row = rows[t]
        on = int(t >= contact and (t-contact) % 240 < 120)
        reaching = t >= 222 and (t-222) % 120 < 5
        clip = 159 if reaching else 12
        z = 336+32*shift if n < 4 else 944
        if (point(row, 11)[2] != z-distance*32 or point(row, 21)[2] != z
                or row[:3] != (n, rows[0][1]+t, 0 if n >= 4 else 3)
                or not row[10] or not row[20] or row[54] != item
                or row[14:17] != (1, 1, 2) or row[24:27] != (on, on, 2)
                or row[31] != clip or row[46] >> 24 != 22):
            raise ValueError(f'{run} {lab} scene at {t}')
    return rows


def snow(root, ffmpeg, run, lab):
    starts = range(465, 946, 240)
    offsets = (*range(-5, 40), *range(118, 130))
    wanted = [t+i for t in starts for i in offsets]
    frames = marked_frames(root/f'azdense{lab}/turn{run}.mkv', ffmpeg, wanted)
    values = {t: f[134:146, 226:238, 0].mean() for t, f in frames}
    for start in starts:
        v = np.array([values[start+i] for i in offsets])
        off, on = v[:5].mean(), v[38:45].mean()
        jump = max(np.abs(np.diff(a)).max() for a in (v[:45], v[45:]))
        yield [jump, v.max()-max(off, on), min(off, on)-v.min(), on-off, v[5:21].max()-off]


def check(root, ffmpeg):
    for i, lab in enumerate('UVYZ'):
        room = read(root, 6136 if i < 2 else 6138, 'ABCD'[i], i)
        old = read(root, 6137, lab, i)
        new = read(root, 6139, lab, i)
        early = 0
        for t in range(190, 1110):
            a, b = old[t], new[t]
            if not shade(room[t]) == shade(a) == shade(b):
                raise ValueError(f'{lab} shade at {t}')
            # Indoor subtraction leaves a 2.98e-8 residue at zero.
            gain = round(point(room[t-1], 56)[1], 6)
            early += int(a[32] and not gain)
            if (not b[8] or not b[17] or b[8] == b[17] or not b[18]
                    or point(b, 19)[0] != 100
                    or point(b, 27) != (1360, 136, 944-32*DISTANCE[i])
                    or point(b, 51) != point(new[190], 51)
                    or b[32] != int(gain > 0) or point(b, 36)[0] != 100*int(gain > 0)
                    or (gain and (point(b, 33) != (1360, 136, 944)
                                  or not np.allclose(point(b, 38), .32*gain, atol=1e-6)
                                  or not np.allclose(point(b, 42), .08*gain, atol=1e-6)))):
                raise ValueError(f'{lab} lighting at {t}')
        read(root, 6136, lab, i)
        runs = (6136, 6137, 6139)
        patches = [np.array(list(snow(root, ffmpeg, r, lab))) for r in runs]
        jumps = [p[:, 0].max() for p in patches]
        final = patches[-1]
        if (early != (64 if i % 2 else 4) or jumps[2] >= 10 or jumps[2] >= jumps[0]
                or final[:, 1:3].max() > 1 or final[:, 3].min() < 36
                or (i % 2 and final[:, 4].max() > 1)):
            raise ValueError(f'{lab} unexpected switch response')
        print(lab, 'early updates before', early, 'after 0, jumps', np.round(jumps, 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    check(args.root, args.ffmpeg)
