"""Verify rapid fluorescent interruptions on private EUR Welcome amiibo traces."""
import argparse
from pathlib import Path
import struct

import numpy as np

from check_lantern_cluster import cluster, marked_frames
from check_wall_switches import PREFIX, ROW, crc32c, point, seal, verify_recovery
from check_cluster_walk import layout_files


def dense(root, bits):
    data, files = cluster(root, bits)
    data = bytearray(data)
    slot = 34
    struct.pack_into('<I', data, 0x9390+4*slot, 0x2c7e)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    for bank in (0, 1):
        name = f'{PREFIX}-{bank}.bin'
        buf = bytearray(files[name])
        struct.pack_into('<I6B', buf, 12+10*slot, 0x2c7e, 42, 29, 4, 2, slot, 112)
        files[name] = buf
    return seal(data, files)


def read(root, run, lab):
    crowded = lab in 'AB'
    if crowded:
        data, files = dense(root, 2 if lab == 'A' else 3)
    else:
        base = root/('far6138'+lab if lab in 'CD' else 'far6136'+('Y' if lab in 'UY' else 'Z'))
        data = (base/'garden_plus.dat').read_bytes()
        files = layout_files(base)
        if lab in 'UV':
            for bank in (0, 1):
                name = f'{PREFIX}-{bank}.bin'
                buf = bytearray(files[name])
                buf[12+10*46+4] = 43
                files[name] = buf
            data, files = seal(data, files)
    verify_recovery(root, run, lab, root/f'rapid6157{lab}', data, files, count=32 if crowded else 2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1300]
    if [r[3] for r in rows] != list(range(1300)):
        raise ValueError(f'{run} {lab} incomplete')
    starts = set()
    for i, period in enumerate((8, 9, 10, 11, 16, 20, 24, 28)):
        first = 220+i*120 if i < 4 else 700+(i-4)*150
        starts.update(first+j*period for j in range(10 if i < 4 else 4))
    power = 0
    actors = (32 if run in (6157, 6161) else 24) if crowded else 2
    for t in range(190, 1300):
        r = rows[t]
        power ^= int(t-3 in starts)
        if (r[4] != int(t in starts or t-1 in starts) or r[37] != actors
                or r[24:27] != (power, power, 2) or r[46] >> 24 != 22
                or r[54] != (0x2c17 if lab in 'CUY' else 0x2c7e)):
            raise ValueError(f'{run} {lab} switch at {t}')
    return rows


def compare(root, lab, room):
    standard = read(root, 6161, lab)
    trial = read(root, 6162, lab)
    before = read(root, 6158, lab)
    original = read(root, 6157, lab) if lab != 'V' else None
    for t in range(190, 1300):
        for row in (standard[t], trial[t]):
            if (room[t][31] != row[31] or room[t][55:62] != row[55:62]
                    or row[9] != room[t][9]):
                raise ValueError(f'{lab} clip or shade at {t}')
    if original:
        print(lab, 'old shade differences', sum(original[t][55:62] != room[t][55:62]
                                               for t in range(190, 1300)))
    if lab in 'AB':
        # The first forty presses never get past the dark startup interval.
        for rows in (standard, trial):
            for r in rows[220:700]:
                if r[32:37] != rows[219][32:37] or r[38:45] != rows[219][38:45]:
                    raise ValueError(f'{lab} dark startup displaced a lamp at {r[3]}')
                if rows is trial and (r[27:30] != rows[219][27:30] or r[51:54] != rows[219][51:54]):
                    raise ValueError(f'{lab} primary point changed at {r[3]}')
        print(lab, 'old dense pivot changes', sum(r[33:36] != before[219][33:36]
                                                  for r in before[220:700]))
        return
    first = lab in 'UV'
    on, pos, rgb, end = (18, 27, 51, 19) if first else (32, 33, 38, 36)
    other, anchor, tint = (32, 33, 38) if first else (18, 27, 51)
    errors = 0
    for t in range(190, 1300):
        r = trial[t]
        gain = round(point(room[t-1], 56)[1], 6)
        errors += abs(before[t][on]*point(before[t], rgb)[0]-.32*gain) > 1e-6
        if (not r[8] or not r[17] or r[8] == r[17] or not r[other]
                or point(r, anchor) != (1392 if first else 1360, 136, 816)
                or point(r, tint) != point(trial[190], tint)
                or r[on] != int(gain > 0) or point(r, end)[0] != 100*r[on]
                or (gain and (point(r, pos) != (1360, 136, 944)
                              or not np.allclose(point(r, rgb), .32*gain, atol=1e-6)))):
            raise ValueError(f'{lab} point at {t}')
    print(lab, 'old point differences', errors)


def video(root, ffmpeg, lab):
    # The camera still tilts during the first block. Use the last short
    # interval block, when the desk shade never leaves zero.
    def variation(run):
        movie = root/f'azdense{lab}/turn{run}.mkv'
        frames = marked_frames(movie, ffmpeg, range(580, 680))
        patches = ((226, 134), (262, 118), (232, 110), (250, 148))
        values = [[f[y:y+12, x:x+12, 0].mean() for x, y in patches] for _, f in frames]
        return np.ptp(values, axis=0).max()

    before, after = variation(6158), variation(6162)
    if before < 30 or after > 1:
        raise ValueError(f'{lab} dense flicker {before} -> {after}')
    print(lab, 'red range', round(before, 2), round(after, 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    root = args.root
    rooms = {lab: read(root, 6157, lab) for lab in 'CD'}
    for lab in 'UVYZAB':
        compare(root, lab, rooms['C' if lab in 'UY' else 'D'])
        if lab in 'AB':
            video(root, args.ffmpeg, lab)
