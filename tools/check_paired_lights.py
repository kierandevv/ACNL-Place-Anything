"""Check matched room and village lighting captures from private EUR WA copies."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import PREFIX, ROW, crc32c, layout_files, verify_recovery
from check_screen_turns import marked_frames
from check_tall_walk import seal

PROFILES = 'ABCDUVYZ'
ITEMS = (0x2a28, 0x2faa)


def fixture(root, bits):
    folder = root/'tall2757D'
    data = bytearray((folder/'garden_plus.dat').read_bytes())
    # Main room, ceiling switch off. Room slots 55 and 65 correspond to
    # floor-state bits 152 and 168 on this save (binary probes R2767).
    data[0x5d92e] = 0
    data[0x5d93a:0x5d97a] = bytes(64)
    data[0x5d97a:0x5dc0a] = struct.pack('<I', 0x7ffe)*164
    for k, item in enumerate(ITEMS):
        struct.pack_into('<I', data, 0x5d97a+4*(55+10*k), item)
        data[0x5d93a+19+2*k] = (bits >> k) & 1
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    files = layout_files(folder)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        layout[12:1812] = bytes(1800)
        for k, item in enumerate(ITEMS):
            power = 1 + ((bits >> k) & 1)
            struct.pack_into('<I6B', layout, 12+10*(46+k), item, 42, 28+k,
                             power << 2, 14+k, 46+k, 112)
        files[name] = layout
    return seal(data, files)


def point(row, start):
    return struct.unpack('<fff', struct.pack('<III', *row[start:start+3]))


def check(root, index, ffmpeg, run):
    lab = PROFILES[index]
    bits = index % 4
    town = index >= 4
    verify_recovery(root, run, lab, root/f'pair2768{lab}', *fixture(root, bits), count=2)
    base = root/f'azdense{lab}'
    path = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    samples = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
    if [r[3] for r in samples] != list(range(800)):
        raise ValueError(f'{lab} missing or repeated updates')
    x, y, z = (1360, 112, 912) if town else (272, 0, 304)
    walking = run >= 2771
    route = []
    changes = []
    for t, row in enumerate(samples):
        if row[:3] != (index, samples[0][1]+t, 0 if town else 3):
            raise ValueError(f'{lab} unexpected scene at {t}')
        if t < 50 or (not walking and t % 100 < 50):
            continue
        offset = 16*(t//100)-32
        if walking:
            px, py, pz = point(row, 5)
            offset = pz-z
            if not (abs(px-x+32) < 5 and py == y and -34 <= offset <= 90):
                raise ValueError(f'{lab} outside route at {t}')
            route.append((px, py, pz, row[9], row[30], row[31]))
            if t > 50 and row[35] != samples[t-1][35]:
                changes.append(t)
        elif (point(row, 5) != (x-32, y, z+offset) or row[9] or row[30:32] != (6, 12)):
            raise ValueError(f'{lab} resident at {t}')
        for k, i in enumerate((10, 20)):
            on = (bits >> k) & 1
            if (not row[i] or point(row, i+1) != (x, y, z+32*k)
                    or row[i+4:i+7] != (on, on, 2)):
                raise ValueError(f'{lab} actor {k} at {t}')
        if bool(row[8]) != town or row[32] != int(town and bool(bits)):
            raise ValueError(f'{lab} point light at {t}')
        if 2773 <= run <= 2775 and bits:
            rgb = (0.32 * bits.bit_count(), 0.16 * (bits & 1), 0)
            for start, scale in ((38, 1), (42, 0.25)):
                if not all(abs(x - y*scale) < 1e-6 for x, y in zip(point(row, start), rgb)):
                    raise ValueError(f'{lab} tint at {t} offset {start}')
        if town and bits:
            sign = bits == 2 or (bits == 3 and offset > 16)
            if point(row, 33) != (x, y+24, z+32*sign):
                raise ValueError(f'{lab} light selection at {t}')

    if walking:
        if len(changes) != (2 if index == 7 else 0):
            raise ValueError(f'{lab} unexpected light changes {changes}')
        if changes:
            print('Outdoor selection changes', changes)
        if not (point(samples[179], 5)[2] < z and point(samples[300], 5)[2] > z+32
                and point(samples[450], 5)[2] < z+16):
            raise ValueError(f'{lab} incomplete return trip')

    # Skip overlapping entrance markers. Compare only within each camera.
    top, left = (142, 180) if town else (119, 191)
    if walking:
        if run in (2774, 2776) and lab in 'UZ':
            # Daylight, resident facing camera. Count red saturation and
            # white pixels separately in matching 28 x 14 face rectangles.
            for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, [191, 197]):
                x, y = (173, 94) if t == 191 else (183, 92)
                face = frame[y:y+14, x:x+28]
                print(lab, t, 'red >= 250', (face[:, :, 0] >= 250).sum(),
                      'all >= 250', (face.min(axis=2) >= 250).sum())
        # Include the upward camera swing outdoors and surrounding scenery.
        return route, {t: frame[30:200, 170:214].mean(axis=(0, 1))
                       for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg,
                                                     [*range(185, 209), *range(345, 369)])}
    return route, {t: (frame[top:top+8, left:left+14].mean(axis=(0, 1)),
                frame[185:195, 120:145].mean(axis=(0, 1)))
            for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, range(180, 800, 100))}


def main():
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--run', type=int, choices=(2768, 2769, 2771, 2773, 2774, 2775, 2776), default=2768)
    args = parser.parse_args()
    for i, lab in enumerate(PROFILES):
        if args.run == 2776 and lab not in 'UZ':
            continue
        if args.run >= 2773 and i < 4:
            continue
        route, values = check(args.root, i, args.ffmpeg, args.run)
        if i % 4 == 0:
            baseline, poses = values, route
        if poses != route:
            raise ValueError(f'{lab} resident path or pose differs from control')
        delta = np.mean([np.subtract(values[t], baseline[t]) for t in values], axis=0)
        label = 'moving crop' if route else 'fixed patches'
        print(lab, label, 'RGB changes', delta.round(2).tolist())


if __name__ == '__main__':
    main()
