"""Verify the private 32-lantern Azahar route against its recovered town."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import PREFIX, ROW, crc32c, layout_files, verify_recovery
from check_group_lights import nearest
from check_paired_lights import point
from check_screen_turns import marked_frames
from check_tall_walk import seal

COLUMNS = (39, 40, 42, 43)


def cluster(root, bits):
    folder = root/'tall2757D'
    data = bytearray((folder/'garden_plus.dat').read_bytes())
    files = layout_files(folder)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        layout[12:1812] = bytes(1800)
        for k in range(32):
            x, z = COLUMNS[k%4], 25+k//4
            item = 0x2c17
            struct.pack_into('<I', data, 0x9390+4*(16+k), item)
            power = 1 + ((bits >> (k%2)) & 1)
            struct.pack_into('<I6B', layout, 12+10*(16+k), item, x, z,
                             power << 2, k%16, 16+k, 112)
        files[name] = layout
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    return seal(data, files)


def check(root, lab, bits, run, ffmpeg):
    verify_recovery(root, run, lab, root/f'many2785{lab}', *cluster(root, bits), count=32)
    base = root/f'azdense{lab}'
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    samples = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 800]
    if [r[3] for r in samples] != list(range(800)):
        raise ValueError(f'{lab} missing updates')
    mask = bits * 0x55555555
    lit = [(COLUMNS[k%4], 25+k//4) for k in range(32) if mask & (1 << k)]
    route = []
    changes = []
    ready = next(r[3] for r in samples if r[13] == 0xffffffff)
    hour, peak = (8, .4) if run in (2787, 2788) else (22, .8)
    for t, row in enumerate(samples):
        if row[:3] != (bits+4, samples[0][1]+t, 0) or row[14]:
            raise ValueError(f'{lab} scene, position or duplicate at {t}')
        if t < 50:
            continue
        if row[46] >> 24 != hour:
            raise ValueError(f'{lab} unexpected hour at {t}')
        if row[10:14] != (0xffffffff, mask, mask, 0xffffffff):
            raise ValueError(f'{lab} actor, switch or shade at {t}')
        if not row[8] or row[32] != bool(bits):
            raise ValueError(f'{lab} light at {t}')
        x, y, z = point(row, 5)
        route.append((x, y, z, row[9], row[30], row[31]))
        if lit:
            if not nearest(lit, (x, z), point(row, 33)):
                raise ValueError(f'{lab} wrong light position at {t}')
            if row[33:36] != samples[t-1][33:36]:
                changes.append(t)
            for start, value in ((38, peak), (42, peak/4)):
                if not all(abs(v-value) < 1e-6 for v in point(row, start)):
                    raise ValueError(f'{lab} white peak at {t}')
    if not (route[0][2] == 880 and route[250][2] > 976 and route[-1][2] < 912):
        raise ValueError(f'{lab} incomplete walk')
    _, frame = next(marked_frames(base/f'turn{run}.mkv', ffmpeg, [180]))
    values = [round(frame[134:138, x-3:x+3].mean()) for x in (70, 126, 239, 294)]
    print(lab, 'ready', ready, 'handoffs', changes, 'visible row', values)
    return route, values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--run', type=int, choices=(2785, 2787), default=2785)
    args = parser.parse_args()
    for bits, lab in enumerate('UVYZ'):
        # Initial R2787 V was displaced by 11.9375 before input.
        run = 2788 if args.run == 2787 and lab == 'V' else args.run
        route, values = check(args.root, lab, bits, run, args.ffmpeg)
        if not bits:
            baseline, unlit = route, values
        elif route != baseline:
            raise ValueError(f'{lab} path or pose differs from unlit control')
        for k, (before, after) in enumerate(zip(unlit, values)):
            on = bits & (1 << (k%2))
            if (on and after-before < 15) or (not on and abs(after-before) > 10):
                if args.run == 2787 and on and before >= 240 and after >= 240:
                    print(lab, 'daylight contrast unresolved in column', k)
                else:
                    raise ValueError(f'{lab} column {k} unexpected visible change {after-before}')


if __name__ == '__main__':
    main()
