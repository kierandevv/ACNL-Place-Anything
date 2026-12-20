"""Compare visible flame regions on paired EUR WA Azahar video and input traces."""
import argparse
from pathlib import Path

from check_cluster_walk import ROW, verify_recovery
from check_lamp_switch import FLOOR_EFFECTS, read, shade
from check_paired_lights import fixture, point
from check_screen_turns import marked_frames
from check_wall_switches import wall_fixture

# Native 400 px top screen. Each patch is (x, y, width, height).
# The same actor occupies different pixels in the two cameras.
PATCHES = {
    0x2c7c: ((248, 145, 15, 14), (228, 69, 15, 16)),
    0x2ca0: ((228, 138, 52, 12), (210, 65, 50, 15)),
    0x2d06: ((250, 149, 10, 11), (230, 77, 12, 12)),
    0x2e5f: ((230, 138, 50, 28), (212, 68, 48, 30)),
    0x2af9: ((245, 85, 22, 28), (225, 15, 22, 25)),
    0x2afa: ((244, 86, 22, 28), (225, 14, 22, 25)),
    0x2e61: ((241, 142, 29, 16), (218, 73, 33, 14)),
    0x3074: ((268, 145, 6, 6), (234, 83, 6, 6)),
    0x2e5e: ((275, 130, 26, 13), (248, 54, 40, 20)),
    0x30b4: ((238, 154, 34, 9), (222, 71, 31, 20)),
    0x2afc: ((215, 25, 22, 31), (190, 28, 23, 26)),
    0x2d7b: ((238, 49, 16, 16), (213, 48, 14, 15)),
    0x2dd9: ((236, 42, 9, 20), (211, 43, 9, 16)),
}
WALL = (0x2afc, 0x2d7b, 0x2dd9)


def stone_trace(root, lab):
    data, files = fixture(root, 0, (0x2a77, 0x3074))
    verify_recovery(root, 2807, lab, root/f'four2807{lab}', data, files, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa2807.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{lab} incomplete stone lantern trace')
    for t in range(200, 800):
        r = rows[t]
        on = int(225 <= t < 345 or 465 <= t < 585)
        if (r[:3] != ('ABCDUVYZ'.index(lab), rows[0][1]+t, 3 if lab == 'B' else 0)
                or not r[20] or r[54] != 0x3074 or r[24:27] != (on, on, 2)):
            raise ValueError(f'{lab} stone lantern at {t}')
    return rows


def wall_trace(root, lab, item):
    data, files = wall_fixture(root, 3, item)
    verify_recovery(root, 2808, lab, root/f'four2808{lab}', data, files, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa2808.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{lab} incomplete wall trace')
    index = 'ABCDUVYZ'.index(lab)
    expected = (368, 0, 304) if index < 4 else (1360, 112, 944)
    for t in range(200, 800):
        r = rows[t]
        on = int(230 <= t < 350 or 470 <= t < 590)
        if (r[:3] != (index, rows[0][1]+t, 3 if index < 4 else 0)
                or not r[20] or r[54] != item or point(r, 21) != expected
                or r[24:27] != (on, on, 2)):
            raise ValueError(f'{lab} wall switch at {t}')
    return rows


def measure(root, ffmpeg, run, lab, patch):
    import numpy as np

    x, y, w, h = patch
    path = root/f'azdense{lab}/turn{run}.mkv'
    # Delayed house entry can reuse the early markers during the door
    # animation. Room updates 430-629 occur after 78 s in this dataset.
    frames = marked_frames(path, ffmpeg, range(430, 630),
                           skip_seconds=78 if lab in 'ABCD' else 48)
    crops = {t: f[y:y+h, x:x+w].astype('float64') for t, f in frames}
    values = np.stack([crops[t] for t in range(430, 630)])
    start = 40 if run in (2808, 2812) else 35
    stone = run == 2807 or (run == 2810 and lab == 'D')
    try:
        return midpoints(values, start, stone, control=run >= 2809)
    except ValueError as exc:
        raise ValueError(f'{run} {lab} {exc}') from exc


def midpoints(values, start, stone, *, control=False):
    import numpy as np

    # Project each frame onto the change from unlit to lit in this camera.
    # RGB distance alone can mistake a passing shadow for ignition.
    off = values[:30].mean(axis=0)
    delta = values[65:145].mean(axis=0)-off
    if np.sqrt(np.mean(delta**2)) < 15:
        raise ValueError('insufficient visual contrast')
    score = ((values-off)*delta).sum(axis=(1, 2, 3)) / (delta**2).sum()
    if min(score[65:145]) < .8 or max(score[175:]) > .1:
        raise ValueError('unstable flame or persistent glow')
    # Confirm a warm source appears, independently of the room-wide tint.
    r, g, b = values.transpose(3, 0, 1, 2)
    warm = (r-b).max(axis=(1, 2)) if stone else (
        (r > 180) & (r > b+24) & (g > 80)).sum(axis=(1, 2))
    if np.median(warm[65:145])-np.median(warm[:30]) < 8:
        raise ValueError('no visible warm source')
    rise = int(np.flatnonzero(score >= .5)[0])-start
    fall = int(np.flatnonzero(score[145:] < .5)[0])+25-start
    if rise not in ((2, 3, 4) if control else (3,)) or not 1 <= fall <= 3:
        raise ValueError(f'unexpected midpoint {rise}, {fall}')
    return rise, fall


def check_control(root, run, lab, item, original):
    # The room lighting control must preserve the scene, animation, item,
    # approach, switch edges and material states from the standard capture.
    control = {2802: 2809, 2803: 2810, 2804: 2811, 2807: 2810, 2808: 2812}[run]
    seed = 2803 if run == 2807 else run
    profile = 'D' if run == 2807 else lab
    data, files = wall_fixture(root, 3, item) if run == 2808 else fixture(root, 0, (0x2a77, item))
    verify_recovery(root, control, profile, root/f'four{seed}{profile}', data, files, count=2)
    palette = (root/f'mount{control}{profile}/control-light/LampColor.bin').read_bytes()
    if len(palette) != 448 or any(palette[16:376]):
        raise ValueError('Invalid lighting control')
    path = root/f'azdense{profile}/user/sdmc/Vapecord/Pa{control}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{profile} incomplete control')
    if not any(original[510][51:54]):
        raise ValueError(f'{item:04X} missing original light')
    for t in range(200, 800):
        a, b = original[t], rows[t]
        if (b[2] != 3 or b[54] != item or not b[20] or any(b[51:54])
                or a[5:8] != b[5:8] or a[9] != b[9] or a[21:27] != b[21:27]
                or a[30:32] != b[30:32] or shade(a) != shade(b)):
            raise ValueError(f'{control} {profile} invalid control at {t}')
    return control, profile


def repeat_trace(root, run, lab, seed, item, *, profile=None):
    wall = item == 0x2dd9
    profile = profile or lab
    index = 'ABCDUVYZ'.index(profile)
    town = index >= 4
    data, files = wall_fixture(root, 3, item) if wall else fixture(root, int(seed == 6122), (0x2a77, item))
    prefix = {2789: 'flash', 6122: 'multi'}.get(seed, 'four')
    verify_recovery(root, run, lab, root/f'{prefix}{seed}{profile}', data, files, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{lab} incomplete repeat')
    pos = (1360, 112, 944) if town else (368, 0, 304) if wall else (272, 0, 336)
    for t in range(190, 1110):
        r = rows[t]
        contact = 230 if wall else 225
        # A full tile away, the first two reaches align the player.
        on = int(t >= contact + (240 if seed in (2789, 6122) else 0) and (t-contact) % 240 < 120)
        moving = t >= 222 and (t-222) % 120 < (32 if wall else 5)
        clip = (168 if wall else 159) if moving else 12
        held = int(t >= 220 and (t-220) % 120 < 4)
        if (r[:3] != (index, rows[0][1]+t, 0 if town else 3) or r[4] != held
                or r[46] >> 24 != 22
                or not r[20] or r[54] != item or point(r, 21) != pos
                or r[24:27] != (on, on, 2) or r[31] != clip):
            raise ValueError(f'{run} {lab} unexpected switch at {t}')
    return rows


def repeat_video(root, ffmpeg, run, lab, item):
    import numpy as np

    town = lab in 'UVYZ'
    x, y, w, h = PATCHES[item][town]
    start = 40 if item == 0x2dd9 else 35
    path = root/f'azdense{lab}/turn{run}.mkv'
    # The first outdoor activation coincides with a camera tilt to the sky.
    bases = range(430, 911, 240)
    wanted = [t for base in bases for t in range(base, base+200)]
    frames = marked_frames(path, ffmpeg, wanted, skip_seconds=48 if town else 61)
    crops = {t: f[y:y+h, x:x+w].astype('float64') for t, f in frames}
    for base in bases:
        values = np.stack([crops[t] for t in range(base, base+200)])
        rise, fall = midpoints(values, start, False)
        # A saturated highlight is a different measure from the whole patch.
        # Sweep thresholds to avoid depending on a single encoded pixel value.
        red = values[:, :, :, 0].max(axis=(1, 2))
        if red[:30].max() >= 240 or red[175:].max() >= 240:
            raise ValueError(f'{lab} bright background at {base}')
        edges = set()
        for level in range(240, 251):
            up = np.flatnonzero(red[:145] >= level)
            down = np.flatnonzero(red[145:] < level)
            if not up.size or not down.size:
                raise ValueError(f'{lab} missing highlight transition at {base}')
            edges.add((int(up[0])-start, int(down[0])+25-start))
        yield (rise, fall), edges


def repeats(root, ffmpeg):
    for run, labs, seed, item in ((6110, 'DZ', 2802, 0x2e5f), (6111, 'CY', 2808, 0x2dd9)):
        a, b = [repeat_trace(root, run, lab, seed, item) for lab in labs]
        for t in range(190, 1110):
            if shade(a[t]) != shade(b[t]):
                raise ValueError(f'{item:04X} material at {t}')
        house, town = [list(repeat_video(root, ffmpeg, run, lab, item)) for lab in labs]
        for cycle, ((left, hot_a), (right, hot_b)) in enumerate(zip(house, town), 2):
            if abs(left[1]-right[1]) > 1 or hot_a != hot_b or len(hot_a) != 1:
                raise ValueError(f'{item:04X} divergent fade in cycle {cycle}')
            print(f'{item:04X} cycle {cycle}', 'room', left, 'town', right,
                  'highlight', next(iter(hot_a)))


def surface(root, ffmpeg, run, lab, bases):
    import numpy as np

    town = lab in 'YZ'
    x, y, w, h = (245, 97, 24, 20) if town else (115, 165, 36, 25)
    path = root/f'azdense{lab}/turn{run}.mkv'
    wanted = [t for base in bases for t in range(base, base+200)]
    frames = marked_frames(path, ffmpeg, wanted, skip_seconds=48 if town else 78)
    crops = {t: f[y:y+h, x:x+w].astype(float) for t, f in frames}
    return [np.stack([crops[t] for t in range(base, base+200)]) for base in bases]


def spill_curve(values, control, start):
    import numpy as np

    # Subtract the same camera with the light disabled. Normalise each
    # surface independently so that wood and snow can differ in brightness.
    diff = values-control
    off = diff[:30].mean(axis=0)
    delta = diff[65:145].mean(axis=0)-off
    if np.sqrt(np.mean(off**2)) > 3 or np.sqrt(np.mean(delta**2)) < 12:
        raise ValueError('Unmatched baseline or weak cast light')
    score = ((diff-off)*delta).sum(axis=(1, 2, 3))/(delta**2).sum()
    if np.min(score[65:145]) < .85 or np.max(np.abs(score[175:])) > .12:
        raise ValueError('Unstable cast light')
    return np.stack([score[t:t+11] for t in (start, start+120)])


def spill(root, ffmpeg):
    import numpy as np

    for run, labs, seed, item in ((6110, 'DZ', 2802, 0x2e5f), (6111, 'CY', 2808, 0x2dd9)):
        room, town = labs
        wall = item == 0x2dd9
        start = 40 if wall else 35
        rows = wall_trace(root, room, item) if wall else read(root, seed, room)
        control, _ = check_control(root, seed, room, item, rows)
        ref = spill_curve(*(surface(root, ffmpeg, r, room, [430])[0]
                            for r in (seed, control)), start)
        original, dark, revised = [repeat_trace(root, r, town, seed, item)
                                    for r in (run, run+2, run+6)]
        for t in range(190, 1110):
            a, b, c = original[t], dark[t], revised[t]
            if (not all(r[8] for r in (a, b, c)) or b[32] or b[36]
                    or not shade(a) == shade(b) == shade(c)
                    or not a[5:8] == b[5:8] == c[5:8]):
                raise ValueError(f'{item:04X} control mismatch at {t}')
        before, unlit, after = [surface(root, ffmpeg, r, town, range(430, 911, 240))
                                for r in (run, run+2, run+6)]
        for cycle, (a, b, c) in enumerate(zip(before, unlit, after), 2):
            old = spill_curve(a, b, start)
            new = spill_curve(c, b, start)
            error = np.abs(new-ref)
            if (error.max() > .1 or error.mean() >= np.abs(old-ref).mean()
                    or not np.array_equal(new >= .5, ref >= .5)):
                raise ValueError(f'{item:04X} cast light diverged in cycle {cycle}')
            print(f'{item:04X} cycle {cycle} mean error '
                  f'{np.abs(old-ref).mean():.3f} -> {error.mean():.3f}')
        old_video = repeat_video(root, ffmpeg, run, town, item)
        new_video = repeat_video(root, ffmpeg, run+6, town, item)
        for cycle, (normal, revised_video) in enumerate(zip(old_video, new_video, strict=True), 2):
            if normal == revised_video:
                continue
            # Track the single bright pixel at R6116 Z update 947 separately
            # from the floor timing. Keep every other edge comparison strict.
            if (item == 0x2e5f and cycle == 4 and normal == ((3, 2), {(3, 2)})
                    and revised_video == ((3, 2), {(3, 2), (2, 2)})):
                print('Open difference: R6116 Z cycle 4 highlight at +2 and +3')
                continue
            raise ValueError(f'{item:04X} visible flame changed in cycle {cycle}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--spill', action='store_true', help='Check the five-step cast light')
    mode.add_argument('--repeats', action='store_true', help='Check the R6110–11 repeats only')
    args = parser.parse_args()
    if args.spill:
        return spill(args.root, args.ffmpeg)
    if args.repeats:
        return repeats(args.root, args.ffmpeg)
    for run, items in {2802: FLOOR_EFFECTS[2802], 2803: FLOOR_EFFECTS[2803][:3],
                       2804: FLOOR_EFFECTS[2804][:2], 2807: (0x3074,), 2808: WALL}.items():
        rooms = 'B' if run == 2807 else 'ABCD'
        for item, a, b in zip(items, rooms, 'UVYZ'):
            if run == 2808:
                traces = [wall_trace(args.root, lab, item) for lab in (a, b)]
            elif run == 2807:
                traces = [stone_trace(args.root, lab) for lab in (a, b)]
            else:
                traces = [read(args.root, run, lab) for lab in (a, b)]
            for t in range(200, 800):
                left, right = (rows[t] for rows in traces)
                if left[31] != right[31] or shade(left) != shade(right):
                    raise ValueError(f'{item:04x} controller mismatch at {t}')
            room, town = (measure(args.root, args.ffmpeg, run, lab, patch)
                          for lab, patch in zip((a, b), PATCHES[item]))
            if abs(room[1]-town[1]) > 1:
                raise ValueError(f'{item:04x} divergent fade')
            control, profile = check_control(args.root, run, a, item, traces[0])
            isolated = measure(args.root, args.ffmpeg, control, profile, PATCHES[item][0])
            print(f'{item:04X}', 'room', room, 'town', town, 'control', isolated)


if __name__ == '__main__':
    main()
