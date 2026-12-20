"""Check floor and panel switches beside an always-on snowman in private Azahar captures."""
import argparse
from pathlib import Path
import struct

import numpy as np

from check_screen_turns import marked_frames
from check_wall_switches import (PREFIX, ROW, crc32c, fixture, point, seal, shade,
                                 verify_recovery, wall_fixture)

ITEMS = (0x2c17, 0x2c7e, 0x2dd9, 0x2fcb)


def spaced(root, index):
    item = ITEMS[index]
    wall = index >= 2
    data, files = wall_fixture(root, 3, item) if wall else fixture(root, 0, (0x2a77, item))
    data = bytearray(data)
    slot = 45 if wall else 46
    if wall:
        struct.pack_into('<I', data, 0x9390+4*slot, 0x2a77)
        struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    distance = (3, 2, 1, 1)[index]
    struct.pack_into('<I', data, 0x5d97a+4*55, 0x7ffe)
    struct.pack_into('<I', data, 0x5d97a+4*(65-10*distance), 0x2a77)
    data[0x5d93a+21-2*distance] = 1
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for bank in (0, 1):
        name = f'{PREFIX}-{bank}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*slot, 0x2a77, 42, 29-distance, 8, slot-32, slot, 112)
        files[name] = layout
    return seal(data, files)


def read(root, run, lab, index):
    data, files = spaced(root, index)
    wall = index >= 2
    verify_recovery(root, run, lab, root/f'wide6129{lab}', data, files, count=3 if wall else 2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{run} {lab} incomplete trace')
    n = 'ABCDUVYZ'.index(lab)
    contact = 230 if wall else 225
    for t in range(190, 1110):
        row = rows[t]
        on = int(t >= contact and (t-contact) % 240 < 120)
        reaching = t >= 222 and (t-222) % 120 < (32 if wall else 5)
        clip = (168 if wall else 159) if reaching else 12
        if (row[:3] != (n, rows[0][1]+t, 0 if n >= 4 else 3)
                or not row[10] or not row[20] or row[54] != ITEMS[index]
                or row[14:17] != (1, 1, 2) or row[24:27] != (on, on, 2)
                or row[31] != clip or row[46] >> 24 != 22):
            raise ValueError(f'{run} {lab} scene at {t}')
    return rows


def light(row, index, amount, adjusted):
    wall = index >= 2
    idle = np.array([1360, 136, (848, 880, 912, 912)[index]])
    lit = np.array([1357, 148, 944] if wall else [1360, 136, 944])
    expected = idle + (lit-idle)*amount
    rgb = np.array(((.64, .64, .64), (.64, .64, .64), (.64, .48, .32), (.64, .528, .4))[index])
    color = .32+(rgb-.32)*amount
    if adjusted:
        # Horizontal squared distance in excess of one tile, in tiles squared.
        color /= 1+amount*(1-amount)*(8, 3, 9/1024, 9/1024)[index]
    if (not row[8] or not row[32] or point(row, 36)[0] != 100
            or not np.allclose(point(row, 33), expected, atol=.0003, rtol=0)
            or not np.allclose(point(row, 38), color, atol=.00001)
            or not np.allclose(point(row, 42), color*.25, atol=.00001)):
        raise ValueError(f'{index} point at {row[3]}')


def snow(root, ffmpeg, run, lab):
    # Stay clear of the player, sign, shadows and snowman silhouette.
    patches = ((250, 50), (250, 70), (260, 83), (260, 100), (226, 134))
    first = 465 if lab in 'UV' else 470
    starts = range(first, first+481, 240)
    offsets = (*range(-5, 40), *range(118, 130))
    wanted = [t+i for t in starts for i in offsets]
    movie = root/f'azdense{lab}/turn{run}.mkv'
    frames = marked_frames(movie, ffmpeg, wanted)
    values = {t: [f[y:y+12, x:x+12, 0].mean() for x, y in patches] for t, f in frames}
    for start in starts:
        v = np.array([values[start+i] for i in offsets])
        off, on = v[:5].mean(0), v[38:45].mean(0)
        jump = max(np.abs(np.diff(a, axis=0)).max() for a in (v[:45], v[45:]))
        excess = (v.max(0)-np.maximum(off, on)).max()
        dip = (np.minimum(off, on)-v.min(0)).max()
        yield np.array([jump, excess, dip])


def check(root, ffmpeg):
    for index, lab in enumerate('UVYZ'):
        room = read(root, 6129, 'ABCD'[index], index)
        runs = (6129, 6130, 6131)
        original, trial, revised = [read(root, r, lab, index) for r in runs]
        for t in range(190, 1110):
            a, b, c = original[t], trial[t], revised[t]
            if not shade(room[t]) == shade(a) == shade(b) == shade(c):
                raise ValueError(f'{lab} shade at {t}')
            amount = point(room[t-1], 56)[1]
            light(a, index, a[24], False)
            light(b, index, amount, False)
            light(c, index, amount, True)
        baseline, trial, final = [np.max(list(snow(root, ffmpeg, r, lab)), axis=0) for r in runs]
        if (final[0] >= baseline[0] or final[1] > 7 or final[2] > 5
                or (index < 2 and final[1] >= trial[1]*.2)):
            raise ValueError(f'{lab} unexpected snow transition {final}')
        print(lab, 'jump, excess, dip', baseline.round(2), trial.round(2), final.round(2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    check(args.root, args.ffmpeg)
