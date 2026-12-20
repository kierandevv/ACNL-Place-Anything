"""Measure point-light response on the player, furniture and snow in R2813."""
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


def check(root, lab, bits, ffmpeg):
    import numpy as np

    verify_recovery(root, 2813, lab, root/f'pair2768{lab}', *fixture(root, bits), count=2)
    base = root/f'azdense{lab}'
    rows = ROW.iter_unpack((base/'user/sdmc/Vapecord/Pa2813.bin').read_bytes())
    samples = [r for r in rows if r[3] < 960]
    if [r[3] for r in samples] != list(range(960)):
        raise ValueError(f'{lab} missing updates')
    ticks = [80*i+j for i in PHASES for j in range(55, 71, 3)]
    values = {}
    for t, frame in marked_frames(base/'turn2813.mkv', ffmpeg, ticks):
        row = samples[t]
        phase = t//80
        height, end = PHASES[phase]
        if (row[0] != bits+4 or row[2] or row[9] or row[30:32] != (6, 12)
                or point(row, 5) != (1328, 112, 944) or row[46] >> 24 != 22):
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
            rgb = (0, 0, 0) if phase == 11 else (.32*bits.bit_count(), .16*(bits & 1), 0)
            for start, scale in ((38, 1), (42, .25)):
                if not all(abs(v-scale*c) < 1e-6 for v, c in zip(point(row, start), rgb)):
                    raise ValueError(f'{lab} colour at {t}')
        values.setdefault(phase, []).append([frame[y:y+h, x:x+w, 0].mean()
                                               for x, y, w, h in PATCHES])
    return {i: np.mean(values[i], axis=0)-np.mean(values[11], axis=0) for i in PHASES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    print('profile, height, range, red changes on face, lamp, near ground, side ground')
    for bits, lab in enumerate('UVYZ'):
        results = check(args.root, lab, bits, args.ffmpeg)
        for i, (height, end) in PHASES.items():
            if i != 11:
                print(lab, height, end, *results[i].round(2))


if __name__ == '__main__':
    main()
