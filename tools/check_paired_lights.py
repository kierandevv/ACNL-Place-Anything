"""Check matched room and village lighting captures from private EUR WA copies."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import PREFIX, ROW, crc32c, layout_files, verify_recovery
from check_screen_turns import marked_frames
from check_tall_walk import seal

PROFILES = 'ABCDUVYZ'
ITEMS = (0x2a28, 0x2faa)
WHITE = (0x2a77, 0x2c17)
REMAKES = {
    2784: ((0x04002a28, 0x08002a28), (3, 3)),
    2786: ((0x04012a28, 0x08022a28), (4, 6)),
}
PALETTE = {3: (.4, .2, 0), 4: (0, .4, 0), 6: (.4, 0, .4)}


def fixture(root, bits, items=ITEMS):
    folder = root/'tall2757D'
    data = bytearray((folder/'garden_plus.dat').read_bytes())
    for k, item in enumerate(items):
        struct.pack_into('<I', data, 0x9390+4*(46+k), item)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    # Main room, ceiling switch off. Room slots 55 and 65 correspond to
    # floor-state bits 152 and 168 on this save (binary probes R2767).
    data[0x5d92e] = 0
    data[0x5d93a:0x5d97a] = bytes(64)
    data[0x5d97a:0x5dc0a] = struct.pack('<I', 0x7ffe)*164
    for k, item in enumerate(items):
        struct.pack_into('<I', data, 0x5d97a+4*(55+10*k), item)
        data[0x5d93a+19+2*k] = (bits >> k) & 1
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    files = layout_files(folder)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        layout[12:1812] = bytes(1800)
        for k, item in enumerate(items):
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
    white = 2777 <= run <= 2781
    seed = 'white2777' if white else 'pair2768'
    items = WHITE if white else ITEMS
    if run in REMAKES:
        seed = f'remake{run}'
        items, classes = REMAKES[run]
        expected = [sum(PALETTE[c][channel] for k, c in enumerate(classes) if bits & (1 << k))
                    for channel in range(3)]
    verify_recovery(root, run, lab, root/f'{seed}{lab}',
                    *fixture(root, bits, items), count=2)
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
        if run in REMAKES:
            if (row[17], row[27]) != items or (t == 150 and (row[18], row[28]) != classes):
                raise ValueError(f'{lab} remake word or native colour at {t}')
            if row[46] >> 24 != 22:
                raise ValueError(f'{lab} unexpected hour at {t}')
            channels = ((38, .8), (42, .2)) if town else ((51, 1),)
            for start, scale in channels:
                if town and not bits:
                    continue
                if not all(abs(x - y*scale) < 1e-6 for x, y in zip(point(row, start), expected)):
                    raise ValueError(f'{lab} remake lighting at {t}')
        if white:
            hour, minute = row[46] >> 24, row[47] & 255
            expected_hour = {2780: 22, 2781: 17}.get(run, 8)
            if hour != expected_hour or minute not in (32, 33):
                raise ValueError(f'{lab} unexpected town clock {hour}:{minute}')
            total = 0.4 * bits.bit_count()
            if not town:
                if not all(abs(v-total) < 1e-6 for v in point(row, 51)):
                    raise ValueError(f'{lab} indoor white sum at {t}')
            elif bits:
                ceiling = 1.0
                if run == 2779:
                    ceiling = 0.5
                elif run == 2781:
                    ceiling = 0.5 + (60 + minute)/360
                for start, scale in ((38, 0.8), (42, 0.2)):
                    if not all(abs(v-min(total, ceiling)*scale) < 1e-6
                               for v in point(row, start)):
                        raise ValueError(f'{lab} outdoor white sum at {t}')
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
        if (white or run in (2774, 2776)) and lab in 'UZ':
            # Daylight, resident facing camera. Count red saturation and
            # white pixels separately in matching 28 x 14 face rectangles.
            for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, [191, 197]):
                x, y = (173, 94) if t == 191 else (183, 92)
                face = frame[y:y+14, x:x+28]
                print(lab, t, 'red >= 250', (face[:, :, 0] >= 250).sum(),
                      'all >= 250', (face.min(axis=2) >= 250).sum())
        # Include the upward camera swing outdoors and surrounding scenery.
        ticks = [*range(185, 209), *range(345, 369)]
        values = {}
        for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, ticks):
            values[t] = frame[30:200, 170:214].mean(axis=(0, 1))
            if t == 203 and (run, lab) in ((2777, 'A'), (2777, 'C'), (2779, 'U'), (2779, 'Y')):
                x, y = (251, 122) if town else (252, 165)
                glass = frame[y-2:y+2, x-4:x+4].mean(axis=(0, 1))
                print(lab, 'morning lantern glass RGB', glass.round(2).tolist())
        return route, values
    return route, {t: (frame[top:top+8, left:left+14].mean(axis=(0, 1)),
                frame[185:195, 120:145].mean(axis=(0, 1)))
            for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, range(180, 800, 100))}


def face_check(root, lab, ffmpeg):
    """Within-scene ABBA exposure probe at the two unoccluded side stops."""
    import numpy as np

    bits = PROFILES.index(lab) % 4
    verify_recovery(root, 2782, lab, root/f'white2777{lab}',
                    *fixture(root, bits, WHITE), count=2)
    base = root/f'azdense{lab}'
    trace = base/'user/sdmc/Vapecord/Pa2782.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{lab} incomplete face trace')
    ticks = [t for t in range(200, 600) if 30 <= t % 50 < 45]
    totals = np.zeros((2, 3), dtype=int)
    for t, frame in marked_frames(base/'turn2782.mkv', ffmpeg, ticks):
        row = rows[t]
        capped = int(t//50 % 4 in (1, 2))
        if (row[2] or row[9] or row[30:32] != (6, 12) or row[46] >> 24 != 8
                or point(row, 5) != (1329 if t < 400 else 1391, 112, 898)
                or (row[14], row[24]) != (bits & 1, bits >> 1)
                or row[32] != bool(bits)):
            raise ValueError(f'{lab} unmatched face sample {t}')
        expected = min(.32*bits.bit_count(), .4 if capped else .8)
        if bits and not all(abs(x-expected) < 1e-6 for x in point(row, 38)):
            raise ValueError(f'{lab} exposure mismatch {t}')
        x, y = (180, 139) if t < 400 else (211, 144)
        face = frame[y:y+14, x:x+28]
        totals[capped] += (1, (face[:, :, 0] >= 250).sum(), (face.min(axis=2) >= 250).sum())
    print(lab, 'before and after [frames, red >= 250, white >= 250]', totals.tolist())


def main():
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    runs = (2768, 2769, 2771, 2773, 2774, 2775, 2776, 2777, 2779, 2780, 2781, 2782, *REMAKES)
    parser.add_argument('--run', type=int, choices=runs, default=2768)
    args = parser.parse_args()
    for i, lab in enumerate(PROFILES):
        if i < 4 and args.run not in REMAKES and args.run not in (2768, 2769, 2771, 2777):
            continue
        if args.run == 2782:
            face_check(args.root, lab, args.ffmpeg)
            continue
        if args.run in (2776, 2780, 2781) and lab not in 'UZ':
            continue
        # Wisp stopped the resident in R2777 U and R2778 Y. Use the
        # unlit repeat as reference for the original three lit walks.
        run = 2778 if args.run == 2777 and lab == 'U' else args.run
        route, values = check(args.root, i, args.ffmpeg, run)
        if i % 4 == 0:
            baseline, poses = values, route
        if poses != route:
            raise ValueError(f'{lab} resident path or pose differs from control')
        delta = np.mean([np.subtract(values[t], baseline[t]) for t in values], axis=0)
        label = 'moving crop' if route else 'fixed patches'
        print(lab, label, 'RGB changes', delta.round(2).tolist())


if __name__ == '__main__':
    main()
