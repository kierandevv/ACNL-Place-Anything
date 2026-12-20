"""Measure point-light response on the player, furniture and snow in isolated Azahar traces."""
import argparse
from pathlib import Path

from check_cluster_walk import ROW, verify_recovery
from check_paired_lights import fixture, point
from check_screen_turns import marked_frames

# Height, end distance. Omit early samples while the camera is moving.
PHASES = {3: (16, 100), 4: (24, 100), 5: (32, 100), 6: (48, 100),
          7: (64, 100), 8: (24, 150), 9: (24, 200), 10: (24, 100), 11: (24, 100)}
PATCHES = ((169, 139, 31, 16), (222, 111, 23, 14),
           (214, 210, 46, 20), (264, 182, 30, 30))


TERRAIN = {i: 9 if i in (4, 6, 8, 11) else 11 for i in PHASES}
MASKS = dict(enumerate((1, 2, 4, 8, 15, 3, 15, 0, 0), 3))
CHANNELS = {3: 'ambient', 4: 'diffuse', 5: 'fragment ambient',
            6: 'control', 7: 'ambient', 8: 'diffuse', 9: 'fragment ambient',
            10: 'control', 11: 'reference'}


def check_channels(samples, lab):
    # R2815 counts calls to the ambient setter and two fragment setters.
    # Each test interval changes just one red component by +0.10.
    expected = [0, 0, 0]
    for t, row in enumerate(samples):
        if row[57:60] != tuple(expected):
            raise ValueError(f'{lab} incorrect channel schedule at {t}')
        phase = t//80
        for k, calls in enumerate((1, 2, 2)):
            if row[54+k] - samples[0][54+k] != t*calls:
                raise ValueError(f'{lab} missing light update at {t}')
            if phase in (3+k, 7+k):
                expected[k] += calls


def check(root, lab, bits, ffmpeg, run=2813):
    import numpy as np

    seed = 'UVYZ'[bits]
    verify_recovery(root, run, lab, root/f'pair2768{seed}', *fixture(root, bits), count=2)
    base = root/f'azdense{lab}'
    rows = ROW.iter_unpack((base/f'user/sdmc/Vapecord/Pa{run}.bin').read_bytes())
    samples = [r for r in rows if r[3] < 960]
    if [r[3] for r in samples] != list(range(960)):
        raise ValueError(f'{lab} missing updates')
    if run == 2815:
        check_channels(samples, lab)
    ticks = [80*i+j for i in PHASES for j in range(55, 71, 3)]
    values = {}
    for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, ticks):
        row = samples[t]
        phase = t//80
        if run == 2816 and bits and row[54:56] != (MASKS[phase],)*2:
            raise ValueError(f'{lab} light set at {t}')
        if run in (2818, 2819):
            mask = TERRAIN[phase] if bits else 9
            if row[54:57] != (mask, mask, 9):
                raise ValueError(f'{lab} point mask at {t}')
        height, end = PHASES[phase] if run == 2813 else (24, 100)
        if (row[0] != bits+4 or row[2] or row[9] or row[30:32] != (6, 12)
                or point(row, 5) != (1328, 112, 944) or row[46] >> 24 != (8 if run == 2818 else 22)):
            raise ValueError(f'{lab} pose or time at {t}')
        for k in range(2):
            on = (bits >> k) & 1
            start = 10+10*k
            if (not row[start] or row[start+4:start+7] != (on, on, 2)
                    or point(row, start+1) != (1360, 112, 912+32*k)):
                raise ValueError(f'{lab} actor at {t}')
        if not row[8] or row[32] != bool(bits):
            raise ValueError(f'{lab} light at {t}')
        if bits:
            expected = (1360, 112+height, 912 if bits == 1 else 944)
            if point(row, 33) != expected or point(row, 36)[:2] != (end, end):
                raise ValueError(f'{lab} range or height at {t}')
            rgb = (0, 0, 0) if run == 2813 and phase == 11 else (.32*bits.bit_count(), .16*(bits & 1), 0)
            if run == 2818 and bits == 3:
                rgb = (.4, .1, 0)
            for start, scale in ((38, 1), (42, .25)):
                if not all(abs(v-scale*c) < 1e-6 for v, c in zip(point(row, start), rgb)):
                    raise ValueError(f'{lab} colour at {t}')
        values.setdefault(phase, []).append([frame[y:y+h, x:x+w, 0].mean()
                                               for x, y, w, h in PATCHES])
    baseline = np.mean(values[11], axis=0)
    changes = {i: np.mean(values[i], axis=0)-baseline for i in PHASES}
    if run in (2818, 2819):
        for phase, delta in changes.items():
            # The face moves during idle. Judge the two fixed ground patches.
            ground = delta[2:]
            if bits and TERRAIN[phase] == 11:
                if not np.all(ground > 5):
                    raise ValueError(f'{lab} missing terrain response in interval {phase}')
            elif not np.all(np.abs(ground) < 1):
                raise ValueError(f'{lab} unexpected terrain response in interval {phase}')
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--channels', action='store_true', help='check R2815 scene lights')
    group.add_argument('--masks', action='store_true', help='check R2816 fragment light sets')
    group.add_argument('--terrain', choices=('night', 'day'), help='check R2819 or R2818')
    args = parser.parse_args()
    if args.channels:
        run, labs, labels = 2815, 'ABCD', CHANNELS
    elif args.terrain == 'night':
        run, labs, labels = 2819, 'ABCD', TERRAIN
    elif args.terrain == 'day':
        run, labs, labels = 2818, 'ABCD', TERRAIN
    elif args.masks:
        run, labs, labels = 2816, 'UVYZ', MASKS
    else:
        run, labs, labels = 2813, 'UVYZ', PHASES
    print('profile, setting, red changes on face, lamp, near ground, side ground')
    for bits, lab in enumerate(labs):
        results = check(args.root, lab, bits, args.ffmpeg, run)
        for i, setting in labels.items():
            if i != 11:
                print(lab, setting, *results[i].round(2))


if __name__ == '__main__':
    main()
