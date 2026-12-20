"""Check the east wall against an open path and a continuous outdoor panel row."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import (PREFIX, ROW, check_buildings, check_town, crc32c,
                                inventories, layout_files, verify_recovery)
from check_panel_walk import point, read, seal, shade


def trace(root, run, lab):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{run} {lab} incomplete')
    return rows


def control(root, run, lab, active):
    # R6153 ABUV had the wrong route IDs. Only CDYZ is paired for that run.
    name = 'ABUV'['CDYZ'.index(lab)] if run == 6154 else lab
    seed = root/f'wallfar6146{lab}'
    post = root/f'mount{run}{name}/post'
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    if (layout_files(seed) != layout_files(post)
            or inventories(data) != inventories((seed/'garden_plus.dat').read_bytes())):
        raise ValueError(f'{run} {name} changed layout or inventory')
    rows = trace(root, run, name)
    for t in range(190, 1110):
        a, b = active[t], rows[t]
        if (b[:3] != (a[0], rows[0][1]+t, a[2]) or b[17:20] != (0, 0, 0x61520000)
                or a[4] != b[4] or a[9] != b[9]):
            raise ValueError(f'{run} {name} recorder at {t}')
        if lab in 'CD':
            if (a[5:8] != b[5:8] or a[31] != b[31] or a[24:27] != b[24:27]
                    or shade(a) != shade(b)):
                raise ValueError(f'{run} {name} room at {t}')
        else:
            # No outdoor switch in this control. A should leave the player idle.
            if (12 if a[31] == 168 else a[31]) != b[31]:
                raise ValueError(f'{run} {name} clip at {t}')
            if run == 6154 and a[5:8] != b[5:8]:
                raise ValueError(f'{run} {name} open path at {t}')
    return rows


def extend(folder):
    data = bytearray((folder/'garden_plus.dat').read_bytes())
    files = layout_files(folder)
    for slot in range(42, 45):
        struct.pack_into('<I', data, 0x9390+4*slot, 0x2fe3)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    for bank in (0, 1):
        name = f'{PREFIX}-{bank}.bin'
        buf = bytearray(files[name])
        for slot in range(42, 45):
            struct.pack_into('<I6B', buf, 12+10*slot, 0x2fe3, 42, slot-16, 3, slot-32, slot, 112)
        files[name] = buf
    return seal(data, files)


def north(rows, t):
    return point(rows[t-1], 5)[2]-point(rows[t], 5)[2]


def check(root):
    for run in (6149, 6150, 6151):
        for i, lab in enumerate('YZ'):
            room = read(root, run, 'CD'[i], i)
            panel = read(root, run, lab, i)
            indoor = control(root, run+3, 'CD'[i], room)
            empty = control(root, run+3, lab, panel)
            if run == 6151:
                print(lab, 'offset open walk matches')
                continue
            name = lab if run == 6149 else 'UV'[i]
            verify_recovery(root, run+6, name, root/f'row6155{lab}',
                            *extend(root/f'wallfar6146{lab}'), count=6)
            row = trace(root, run+6, name)
            for t in range(190, 1110):
                a, b = indoor[t], row[t]
                if (b[:3] != (i+6, row[0][1]+t, 0) or a[4] != b[4] or a[9] != b[9]
                        or a[31] != b[31] or a[24:27] != b[24:27] or shade(a) != shade(b)
                        or any(abs(x+d-y) > .001 for x, d, y in
                               zip(point(a, 5), (992, 112, 576), point(b, 5)))):
                    raise ValueError(f'{run+6} {name} row at {t}')
            # The one-panel route clears the edge partway through this walk.
            speeds = [north(r, 512) for r in (indoor, row, panel, empty)]
            if abs(speeds[2]-speeds[3]) > .001 or speeds[2]-speeds[0] < .3:
                raise ValueError(f'{lab} missing edge change')
            print(lab, run, 'room, row, panel, empty', *(round(v, 4) for v in speeds))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    check(parser.parse_args().root)
