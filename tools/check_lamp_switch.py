"""Compare switch contact, flicker, fade and shade timing in private Azahar captures."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import PREFIX, ROW, verify_recovery
from check_paired_lights import fixture
from check_screen_turns import marked_frames
from check_tall_walk import seal

MODELS = (0x2c17, 0x2c7e, 0x2faa, 0x2fcb)


FLOOR_EFFECTS = {
    2802: (0x2c7c, 0x2ca0, 0x2d06, 0x2e5f),
    2803: (0x2af9, 0x2afa, 0x2e61, 0x3074),
    2804: (0x2e5e, 0x30b4, 0x2c7c, 0x2ca0),
}


def panel(root):
    data, files = fixture(root, 0, (0x2fe3, 0x2fcb))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*46, 0x2fe3, 42, 29, 3, 14, 46, 112)
        struct.pack_into('<I6B', layout, 12+10*47, 0x2fcb, 128+42, 29, 7, 15, 47, 47)
        files[name] = layout
    return seal(data, files)


def read(root, run, lab):
    index = 'ABCDUVYZ'.index(lab)
    effect = run in FLOOR_EFFECTS
    model = FLOOR_EFFECTS.get(run, MODELS)[index % 4]
    wall = lab == 'Z' and not effect
    seed = f'four{run}' if effect else 'panel2791' if wall else 'flash2789'
    data, files = panel(root) if wall else fixture(root, 0, (0x2a77, model))
    verify_recovery(root, run, lab, root/f'{seed}{lab}', data, files, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{lab} incomplete trace')
    edges = []
    for t, r in enumerate(rows):
        if r[:3] != (index, rows[0][1]+t, 3 if index < 4 else 0):
            raise ValueError(f'{lab} scene changed at {t}')
        if t < 180:
            continue
        if not r[20] or r[54] != model or r[26] != 2 or r[24] != r[25]:
            raise ValueError(f'{lab} model or switch at {t}')
        if r[24] != rows[t-1][24]:
            edges.append(t)
        if effect:
            clip = 159 if 222 <= t < 587 and (t-222)%120 < 5 else 12
            if r[31] != clip:
                raise ValueError(f'{lab} {model:04x} clip {r[31]} at {t}')
    expected = [230, 350, 470, 590] if wall else [465, 585]
    if effect:
        expected = [225, 345, 465, 585]
    if edges != expected:
        raise ValueError(f'{lab} unexpected switch times {edges}')
    return rows


def shade(row):
    # Material mode, target, current and submitted value, animation counters.
    return (row[55] & 255, *row[56:59], row[60], row[61] & 255)


def check_video(root, ffmpeg):
    patches = {
        'C': (465, slice(147, 168), slice(240, 271)),
        'Y': (465, slice(71, 95), slice(224, 255)),
        'Z': (470, slice(50, 80), slice(231, 233)),
    }
    for lab, (start, y, x) in patches.items():
        ticks = [start+i for i in (*range(34), *range(119, 127))]
        frames = marked_frames(root/f'azdense{lab}/turn2793.mkv', ffmpeg, ticks)
        levels = {t-start: float(frame[y, x].mean()) for t, frame in frames}
        if (max(levels[i] for i in range(15)) > levels[0]+5 or
                levels[15] < levels[0]+10 or levels[17]-levels[19] < 15 or
                levels[22]-levels[24] < 15 or levels[30]-levels[0] < 65 or
                levels[119]-levels[126] < 65 or abs(levels[126]-levels[0]) > 5):
            raise ValueError(f'{lab} rendered switch sequence {levels}')
        print(lab, 'visible delay, two dips, steady on and off')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--run', type=int, choices=(2792, 2793, *FLOOR_EFFECTS), default=2792)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    effect = args.run in FLOOR_EFFECTS
    profiles = 'ABCDUVYZ' if effect else 'ABCUVY'
    rows = {lab: read(args.root, args.run, lab) for lab in profiles}
    mid = len(profiles)//2
    for a, b in zip(profiles[:mid], profiles[mid:]):
        for t in range(180, 800):
            left, right = rows[a][t], rows[b][t]
            if left[31] != right[31] or shade(left) != shade(right):
                raise ValueError(f'{a}/{b} mismatch at {t}')
        print(a, b, 'matched reach and shade')
    if effect or args.run == 2792:
        return
    rows['Z'] = read(args.root, args.run, 'Z')
    for t in (230, 470):
        for offset in range(200):
            if shade(rows['Z'][t+offset]) != shade(rows['C'][465+offset]):
                raise ValueError(f'Wall flicker mismatch at {t+offset}')
    print('Round sign matches floor sign relative to each switch')
    check_video(args.root, args.ffmpeg)


if __name__ == '__main__':
    main()
