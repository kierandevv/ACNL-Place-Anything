"""Check cast light and lamp material timing in lossless EUR WA Azahar captures."""
import argparse
from pathlib import Path
import subprocess

import numpy as np

from check_flame_video import repeat_trace, repeat_video, shade
from check_lamp_switch import MODELS
from check_paired_lights import point
from check_screen_turns import marked_frames


def movie(root, ffmpeg, run, lab):
    path = root/f'azdense{lab}/turn{run}.mkv'
    probe = subprocess.run([ffmpeg, '-hide_banner', '-i', str(path), '-frames:v', '1',
                            '-f', 'null', '-'], capture_output=True, check=True)
    if not any(b'Video: png' in line and b'rgb24' in line and b'400x480' in line
               for line in probe.stderr.splitlines()):
        raise ValueError(f'{path} requires native lossless RGB')
    return path


def ground(root, ffmpeg, run, lab):
    path = movie(root, ffmpeg, run, lab)
    town = lab in 'UVY'
    # Clear snow to the right. The older crop includes the red cafe sign.
    x, y, w, h = (266, 98, 10, 14) if town else (115, 165, 36, 25)
    taps = range(465, 946, 240)
    offsets = (*range(-8, 37), *range(115, 127))
    wanted = [t+i for t in taps for i in offsets]
    frames = marked_frames(path, ffmpeg, wanted, skip_seconds=48 if town else 78)
    crops = {t: f[y:y+h, x:x+w].astype(float) for t, f in frames}
    for tap in taps:
        values = np.stack([crops[tap+i] for i in offsets])
        off = values[:6].mean(0)
        delta = values[40:45].mean(0)-off
        if np.sqrt(np.mean(delta**2)) < 12:
            raise ValueError(f'{lab} insufficient ground contrast at {tap}')
        score = ((values-off)*delta).sum(axis=(1, 2, 3))/(delta**2).sum()
        yield np.concatenate((score[8:40], score[50:57]))


def lamps(root, ffmpeg):
    for item, room, town in zip(MODELS[:3], 'ABC', 'UVY', strict=True):
        cases = [(6119, room), (6119, town), (6121, town)]
        a, b, c = [repeat_trace(root, run, lab, 2789, item) for run, lab in cases]
        for t in range(190, 1110):
            if not shade(a[t]) == shade(b[t]) == shade(c[t]):
                raise ValueError(f'{item:04X} shade at {t}')
        curves = [ground(root, ffmpeg, run, lab) for run, lab in cases]
        for tap, left, old, new in zip(range(465, 946, 240), *curves, strict=True):
            target = [point(a[tap+i-1], 56)[1] for i in (*range(32), *range(120, 127))]
            if np.max(np.abs(left-target)) > .05 or np.max(np.abs(new-left)) > .06:
                raise ValueError(f'{item:04X} brightness at {tap}: {left} vs {new}')
            if item != MODELS[0] and (old[5] < .9 or max(left[:16]) > .05
                                      or left[18]-left[20] < .15 or left[23]-left[25] < .15):
                raise ValueError(f'{item:04X} missing fluorescent contrast at {tap}')
            print(f'{item:04X} at {tap} max error '
                  f'{np.abs(old-left).max():.3f} -> {np.abs(new-left).max():.3f}')


def shared_trace(original, revised, item):
    for t in range(190, 1110):
        # Previous shade submission drives the indoor brightness. In the
        # baseline the source jumped directly to the new logical switch.
        gain = point(revised[t-1], 56)[1]
        for row, level in ((original[t], original[t][24]), (revised[t], gain)):
            red = .32*(1+level)
            other = .32 if item == 0x2faa else red
            expected = np.array([red, other, other])
            if (not row[8] or row[32] != 1 or point(row, 36)[0] != 100
                    or not np.allclose(point(row, 33), (1360, 136, 912+32*level), atol=.0002, rtol=0)
                    or not np.allclose(point(row, 38), expected)
                    or not np.allclose(point(row, 42), expected*.25)):
                raise ValueError(f'{item:04X} shared point at {t}, expected fraction {level}')


def shared_lamps(root, ffmpeg):
    for item, room, town in zip(MODELS[:3], 'ABC', 'UVY', strict=True):
        # Wisp intercepted inputs in R6122 Y and R6125 V.
        cases = [(6122, room), (6123 if town == 'Y' else 6122, town),
                 (6126 if town == 'V' else 6125, town)]
        a, b, c = [repeat_trace(root, run, lab, 6122, item) for run, lab in cases]
        for t in range(190, 1110):
            if (not shade(a[t]) == shade(b[t]) == shade(c[t])
                    or any(not r[10] or r[14:17] != (1, 1, 2) for r in (a[t], b[t], c[t]))):
                raise ValueError(f'{item:04X} switched shade or snowman state at {t}')
        shared_trace(b, c, item)
        curves = [ground(root, ffmpeg, run, lab) for run, lab in cases]
        for tap, left, old, new in zip(range(465, 946, 240), *curves, strict=True):
            error = np.abs(new-left)
            baseline = np.abs(old-left).mean()
            if (error.mean() >= baseline or error.max() >= .4 or abs(new[0]) > .05
                    or abs(new[32]-1) > .05 or abs(new[-1]) > .05):
                raise ValueError(f'{item:04X} shared brightness at {tap}: {new}')
            if item != MODELS[0] and (max(new[:16]) > .05 or new[18] <= new[20]
                                      or new[23] <= new[25]):
                raise ValueError(f'{item:04X} lost fluorescent sequence at {tap}')
            print(f'{item:04X} at {tap} shared mean error {baseline:.3f} -> '
                  f'{error.mean():.3f}, peak {error.max():.3f}')


def candles(root, ffmpeg):
    for run, labs, seed, item in ((6118, 'DZ', 2802, 0x2e5f), (6120, 'CY', 2808, 0x2dd9)):
        a, b = [repeat_trace(root, run, lab, seed, item) for lab in labs]
        if any(shade(a[t]) != shade(b[t]) for t in range(190, 1110)):
            raise ValueError(f'{item:04X} controller mismatch')
        for lab in labs:
            movie(root, ffmpeg, run, lab)
            cycles = list(repeat_video(root, ffmpeg, run, lab, item))
            # The wall fixture's whole crop still fades earlier outside.
            expected = ((3, 1 if lab == 'Y' else 2), {(2, 2)})
            if cycles != [expected]*3:
                raise ValueError(f'{lab} changed flame response {cycles}')
            print(f'{item:04X} {lab} three cycles {expected}')
        if item == 0x2e5f:
            path = root/'azdenseZ/turn6118.mkv'
            pixels = [tuple(f[72, 245]) for _, f in marked_frames(path, ffmpeg, (467, 707, 947))]
            if pixels != [(255, 239, 214)]*3:
                raise ValueError(f'Birthday highlight differs across cycles {pixels}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    candles(args.root, args.ffmpeg)
    lamps(args.root, args.ffmpeg)
    shared_lamps(args.root, args.ffmpeg)
