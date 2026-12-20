"""Compare wall lights and round sign rotations between the house and town."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import PREFIX, ROW, crc32c, verify_recovery
from check_lamp_switch import shade
from check_paired_lights import fixture, point
from check_screen_turns import marked_frames
from check_tall_walk import seal
from check_wall_lights import LIGHTS

# Compare complete pairs from one run. Keep the original failures separate.
REPEATS = {(2798, 1): 2801, (2799, 2): 2801, (2799, 3): 2801, (2800, 3): 2796}
RETEST = (0x2fcb, 0x2afc, 0x2d7b, 0x2dd9)


def wall_fixture(root, turn, item):
    data, files = fixture(root, 0, (0x2fe3, item))
    data = bytearray(data)
    data[0x5d97a:0x5dc0a] = struct.pack('<I', 0x7ffe)*164
    slot = (24, 51, 93, 58)[turn]
    struct.pack_into('<I', data, 0x5d97a+4*slot, item | (turn << 30))
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*46, 0x2fe3, 42, 29, turn, 14, 46, 112)
        struct.pack_into('<I6B', layout, 12+10*47, item, 128+42, 29, turn+4, 15, 47, 47)
        files[name] = layout
    return seal(data, files)


def read(root, run, lab):
    index = 'ABCDUVYZ'.index(lab)
    turn = index % 4
    town = index >= 4
    seed = run if run >= 2797 else 2794
    if seed == 2801:
        item = RETEST[turn]
    elif seed >= 2797:
        item = LIGHTS[4*(seed-2797)+turn]
    else:
        item = 0x2fcb
    verify_recovery(root, run, lab, root/f'four{seed}{lab}',
                    *wall_fixture(root, turn, item), count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{lab} incomplete trace')
    position = (1360, 112, 944) if town else (
        (240, 0, 208), (144, 0, 304), (208, 0, 432), (368, 0, 304))[turn]
    for t in range(200, 800):
        r = rows[t]
        if r[:3] != (index, rows[0][1]+t, 0 if town else 3):
            raise ValueError(f'{lab} scene changed at {t}')
        on = int(230 <= t < 350 or 470 <= t < 590)
        if (not r[20] or r[54] != item or r[24:27] != (on, on, 2)
                or point(r, 21) != position):
            raise ValueError(f'{lab} sign at {t}')
        clip = 168 if 222 <= t < 614 and (t-222)%120 < 32 else 12
        if r[31] != clip:
            raise ValueError(f'{lab} clip {r[31]} at {t}')
    return rows


def visible(root, ffmpeg):
    # The second activation has settled cameras and an unobscured upper arc.
    for lab, y, x in (('A', 75, 186), ('U', 29, 175)):
        movie = root/f'azdense{lab}/turn2794.mkv'
        ticks = [*range(470, 504), *range(589, 597)]
        w, h = (26, 13) if lab == 'A' else (24, 8)
        levels = {t-470: float(f[y:y+h, x:x+w].mean())
                  for t, f in marked_frames(movie, ffmpeg, ticks)}
        if (max(abs(levels[t]-levels[0]) for t in range(15)) > 5 or
                levels[15]-levels[0] < 15 or levels[17]-levels[19] < 20 or
                levels[22]-levels[24] < 20 or levels[119]-levels[0] < 90 or
                abs(levels[126]-levels[0]) > 5):
            raise ValueError(f'{lab} visible sign response {levels}')
        print(lab, 'off, first rise, on, off', [round(levels[t]) for t in (0, 15, 119, 126)])


def smooth_fade(root, run, ffmpeg):
    # Same front-facing mount in the two cameras. Keep the player out of
    # the sampled light surface throughout the second switch cycle.
    patches = {
        2797: ((178, 29, 9, 13), (174, 32, 7, 11)),
        2798: ((190, 6, 14, 11), (184, 11, 12, 11)),
        2799: ((193, 26, 13, 9), (186, 31, 11, 7)),
        2800: ((196, 37, 8, 10), (188, 31, 8, 6)),
    }
    for lab, (x, y, w, h) in zip('AU', patches[run]):
        movie = root/f'azdense{lab}/turn{run}.mkv'
        ticks = [*range(468, 479), *range(588, 599)]
        levels = {t: float(f[y:y+h, x:x+w].mean())
                  for t, f in marked_frames(movie, ffmpeg, ticks)}
        if (abs(levels[469]-levels[468]) > 5 or levels[470]-levels[469] < 20
                or levels[478]-levels[469] < 85 or levels[589]-levels[598] < 85
                or abs(levels[598]-levels[469]) > 8):
            raise ValueError(f'{lab} unexpected visible fade {levels}')
        print(lab, 'visible rise at 470 and return to baseline')


def offsets(row):
    x, _, z = point(row, 5)
    return x%32-16, z%32-16


def alignment(root, run):
    for turn, (room, town) in enumerate(zip('ABCD', 'UVYZ')):
        source = REPEATS.get((run, turn), run)
        indoor = read(root, source, room)
        outdoor = read(root, source, town)
        if 2797 <= run <= 2800 and indoor[220][54] != LIGHTS[4*(run-2797)+turn]:
            raise ValueError('Repeat changed the model')
        largest = 0
        for t in range(200, 800):
            a, b = indoor[t], outdoor[t]
            if shade(a) != shade(b) or a[9] != b[9] or a[9] != ((turn+2)%4)*16384:
                raise ValueError(f'{room}/{town} yaw or shade mismatch at {t}')
            if run != 2794 and 220 <= t < 614 and (t-220)%120 < 34:
                error = max(abs(x-y) for x, y in zip(offsets(a), offsets(b)))
                largest = max(largest, error)
                if error > .005:
                    raise ValueError(f'{room}/{town} alignment mismatch at {t}: {error}')
                if (t-220)%120 == 0 and max(map(abs, offsets(a))) < 5:
                    raise ValueError(f'{room} missing off-centre start at {t}')
        print(run, 'source', source, room, town, hex(indoor[220][54]), 'matched', largest if run != 2794 else '')


def clearance(root):
    # Two observed overlaps at initial load, before the support exists.
    for turn, lab in ((2, 'Y'), (3, 'Z')):
        verify_recovery(root, 2795, lab, root/f'four2794{lab}',
                        *wall_fixture(root, turn, 0x2fcb), count=2)
        path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa2795.bin'
        rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
        if [r[3] for r in rows] != list(range(800)):
            raise ValueError(f'{lab} incomplete clearance trace')
        for t, row in enumerate(rows):
            x, _, z = point(row, 5)
            gap = 928-z if turn == 2 else 1344-x
            if t < 300 and (gap != 10 or row[20] or row[54]):
                raise ValueError(f'{lab} overlap at {t}')
            if t >= 302 and (row[54] != 0x2fcb or not row[20]):
                raise ValueError(f'{lab} missing sign after clearing the panel at {t}')
        if [t for t in range(1, 800) if rows[t][24] != rows[t-1][24]] != [350, 470, 590]:
            raise ValueError(f'{lab} switch after clearance')
        print(lab, 'waited for clearance and restored')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--run', type=int, choices=range(2794, 2802))
    args = parser.parse_args()
    for run in ([args.run] if args.run else range(2794, 2801)):
        if run == 2795:
            clearance(args.root)
            continue
        if run == 2794:
            visible(args.root, args.ffmpeg)
        if 2797 <= run <= 2800:
            smooth_fade(args.root, run, args.ffmpeg)
        alignment(args.root, run)


if __name__ == '__main__':
    main()
