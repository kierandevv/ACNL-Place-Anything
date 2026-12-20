"""Compare four-tile panel and floor transitions with indoor and unlit controls."""
import argparse
from pathlib import Path
import struct

import numpy as np

from check_distant_walk import ground
from check_wall_switches import PREFIX, ROW, crc32c, point, seal, shade, verify_recovery, wall_fixture

PANELS = (0x2dd9, 0x2fcb)
WALKS = (517, 543, 761, 769, 1005, 1031)
SWITCHES = tuple(range(230, 951, 120))


def read(root, run, lab, index):
    item = PANELS[index]
    data, files = wall_fixture(root, 3, item)
    data = bytearray(data)
    struct.pack_into('<I', data, 0x9390+4*45, 0x2a77)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    struct.pack_into('<I', data, 0x5d97a+4*35, 0x2a77)
    struct.pack_into('<I', data, 0x5d97a+4*58, 0x7ffe)
    struct.pack_into('<I', data, 0x5d97a+4*78, item | (3 << 30))
    data[0x5d93a+15] = 1
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for bank in (0, 1):
        name = f'{PREFIX}-{bank}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*45, 0x2a77, 42, 25, 8, 13, 45, 112)
        files[name] = layout
    verify_recovery(root, run, lab, root/f'wallfar6146{lab}', *seal(data, files), count=3)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{run} {lab} incomplete')
    for t in range(190, 1043 if run < 6149 else 1110):
        r = rows[t]
        on = int(t >= 230 and (t-230) % 240 < 120)
        if (r[54] != item or r[14:17] != (1, 1, 2) or r[24:27] != (on, on, 2)
                or r[46] >> 24 != 22 or point(r, 21)[2]-point(r, 11)[2] != 128):
            raise ValueError(f'{lab} {run} actor at {t}')
    return rows


def check(root, index, lab):
    old, dark, new = [read(root, run, lab, index) for run in (6146, 6147, 6148)]
    # The last full-speed reset conflicts with held input. Check through
    # the last complete crossing, then use the slower runs for all taps.
    for t in range(190, 1043):
        a, b, c = old[t], dark[t], new[t]
        if (a[32:45] != b[32:45] or not a[4:8] == b[4:8] == c[4:8]
                or not a[31] == b[31] == c[31] or not shade(a) == shade(b) == shade(c)
                or not c[32] or point(c, 36)[0] != 100
                or point(c, 33) not in ((1360, 136, 816), (1357, 148, 944))
                or not np.allclose(point(c, 42), np.array(point(c, 38))*.25, atol=1e-6)):
            raise ValueError(f'{lab} outdoor comparison at {t}')
        if t in WALKS and a[33:36] == old[t-1][33:36]:
            raise ValueError(f'{lab} missing crossing at {t}')
        if any(start <= t < start+12 for start in WALKS):
            if c[33:36] != new[t-1][33:36] and any(point(c, 38)):
                raise ValueError(f'{lab} changed position while lit at {t}')
        elif not any(start <= t < start+30 for start in SWITCHES) and a[33:45] != c[33:45]:
            raise ValueError(f'{lab} steady point changed at {t}')

    for start in WALKS:
        moved = [t for t in range(start, start+6) if new[t][33:36] != new[t-1][33:36]]
        if moved != [start+(1 if start == 769 else 5)]:
            raise ValueError(f'{lab} handoff at {start}')
    for run in (6149, 6150, 6151):
        room, town = [read(root, run, name, index) for name in ('CD'[index], lab)]
        differences = 0
        for t in range(190, 1110):
            a, b = room[t], town[t]
            if a[4] != b[4] or a[31] != b[31] or a[9] != b[9] or shade(a) != shade(b):
                raise ValueError(f'{lab} {run} indoor comparison at {t}')
            differences += any(abs(x+d-y) > .001 for x, d, y in
                               zip(point(a, 5), (992, 112, 576), point(b, 5)))
        for start in range(230, 1071, 120):
            # Use the first stationary switch as the colour reference.
            # Walking alters the snowman weight as the camera follows.
            on = town[start][24]
            dim = np.array(point(town[229], 38))
            bright = np.array(point(town[260], 38))
            for t in range(start, start+31):
                gain = round(point(room[t-1], 56)[1], 6)
                if on and index:
                    panel = gain > 0
                    rgb = bright*gain if panel else dim*(.5 if point(room[t], 56)[1] > .01 else 1)
                else:
                    step = round(gain*5)
                    panel = step >= 2
                    rgb = (dim, dim*.5, bright*.25, bright*.5, bright*.75, bright)[step]
                pos = (1357, 148, 944) if panel else (1360, 136, 816)
                stationary = town[t][5:8] == town[229][5:8]
                if point(town[t], 33) != pos or (stationary and not np.allclose(point(town[t], 38), rgb, atol=1e-6)):
                    raise ValueError(f'{lab} {run} switch at {t}')
        if run == 6151 and differences:
            raise ValueError(f'{lab} offset walk diverged')
        print(lab, run, 'position differences', differences)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for i, label in enumerate('YZ'):
        check(args.root, i, label)
        ground(args.root, args.ffmpeg, label, sorted(WALKS+SWITCHES), (6146, 6147, 6148), 60)
