"""Separate flame coverage and cast light on isolated EUR WA candlestick captures."""
import argparse
from pathlib import Path
import subprocess

import numpy as np

from check_flame_video import repeat_trace, shade
from check_lossless_lights import movie
from check_paired_lights import point
from check_screen_turns import marked_frames


def extract(root, ffmpeg, lab, run):
    town = lab == 'Y'
    path = root/f'azdense{lab}/turn{run}.mkv'
    x = 215 if town else 240
    wanted = {t for b in (590, 830, 1070) for t in range(b-30, b+30)}
    if run == 6120:
        stream = marked_frames(movie(root, ffmpeg, run, lab), ffmpeg, wanted, skip_seconds=48 if town else 61)
        frames = {t: f[29:77, x-18:x+19].copy() for t, f in stream}
    else:
        frames = high_resolution(path, ffmpeg, x, wanted, town)
    return np.stack([frames[t] for t in sorted(frames)]).reshape(3, 60, -1, frames[590].shape[1], 3)


def high_resolution(path, ffmpeg, x, wanted, town):
    probe = subprocess.run([ffmpeg, '-hide_banner', '-i', str(path), '-frames:v', '1',
                            '-f', 'null', '-'], capture_output=True, check=True)
    if not any(b'Video: png' in line and b'rgb24' in line and b'1200x1440' in line
               for line in probe.stderr.splitlines()):
        raise ValueError(f'{path} requires 3x lossless RGB')
    # Keep the top-screen crop and a 480 x 12 marker strip together.
    filters = (f'split[a][b];[a]crop=480:144:{x*3-240}:87[c];'
               '[b]crop=480:12:150:741[d];[c][d]vstack')
    cmd = [ffmpeg, '-loglevel', 'error', '-i', str(path), '-filter_complex', filters,
           '-ss', str(48 if town else 68), '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24',
           '-f', 'rawvideo', 'pipe:1']
    frames = {}
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        try:
            while wanted:
                data = p.stdout.read(480*156*3)
                if len(data) != 480*156*3:
                    raise ValueError(f'{path} missing {len(wanted)} frames')
                a = np.frombuffer(data, dtype='u1').reshape(156, 480, 3)
                cells = a[144:, :, 1].reshape(12, 16, 30)[:, :, 6:24]
                word = sum(1 << i for i, on in enumerate(cells.mean((0, 2)) > 127) if on)
                tick = word & 8191
                if word >> 13 == 5 and tick in wanted:
                    frames[tick] = a[:144, 186:297].copy()
                    wanted.remove(tick)
        finally:
            p.stdout.close()
            if p.poll() is None:
                p.terminate()
    return frames


def measures(frames, town):
    # The two cameras have unequal magnification. Keep the same three
    # flames and calibrate against their own lit and unlit samples.
    scale = frames.shape[2] // 48
    y, h = (14, 16) if town else (13, 20)
    patch = frames[:, :, y*scale:(y+h)*scale, 14*scale:23*scale].astype(float)

    def project(values):
        off = values[:, 40:].mean(axis=1, keepdims=True)
        delta = values[:, :22].mean(axis=1, keepdims=True) - off
        norm = (delta**2).sum((2, 3, 4))
        if np.any(norm < 1):
            raise ValueError('No lit signal')
        return ((values-off)*delta).sum((2, 3, 4)) / norm

    score = project(patch)
    # Use the two outermost strips as background references per scanline.
    edges = np.concatenate((patch[:, :, :, :scale], patch[:, :, :, -scale:]), axis=3)
    adjusted = project(patch - edges.mean(axis=3, keepdims=True))
    peak = patch[:, :, :, :, 0].max((2, 3))
    hot = (patch[:, :, :, :, 0] >= 240).sum((2, 3))
    lit = hot[:, :22].mean(axis=1, keepdims=True)
    if np.any(lit == 0):
        raise ValueError('Missing candle highlights')
    area = hot / lit
    spill = edges[:, :, :, :, 0].mean((2, 3))
    return score, adjusted, peak, area, spill


def panel_sweep(root, ffmpeg, baseline):
    rows = repeat_trace(root, 6177, 'B', 2808, 0x2dd9, profile='Y')
    if any(shade(rows[t]) != shade(baseline[t]) for t in range(190, 1110)):
        raise ValueError('Panel test changed the material timing')
    shifts = (0, -4, -8, -12, -16, -24, -32, 12)
    wanted = []
    for base in (490, 730, 970):
        for i in range(16):
            for j in (2, 3, 4):
                t = base + i*6 + j
                r = rows[t]
                if (not r[32] or point(r, 36)[0] != 100 or r[37] != (11 if i < 8 else 15)
                        or point(r, 33) != (1357+shifts[i % 8], 148, 944)):
                    raise ValueError(f'Invalid light sweep at {t}')
                wanted.append(t)
    path = movie(root, ffmpeg, 6177, 'B')
    patches = {}
    for t, f in marked_frames(path, ffmpeg, wanted):
        # Two distant snow strips, the panel edge and nearby snow.
        patches[t] = [f[43:59, 211, 0].mean(), f[43:59, 219, 0].mean(),
                      f[75:95, 236:238, 0].mean(), f[98:112, 266:276, 0].mean()]
    means = np.array([patches[t] for t in wanted]).reshape(3, 2, 8, 3, 4).mean(axis=3)
    span = np.ptp(means, axis=2)
    if (np.any(span[:, :, :2] > .1) or np.any(span[:, :, 2:] < 25)
            or np.max(abs(means[:, 0]-means[:, 1])) > .1):
        raise ValueError('Unexpected panel or ground response')
    print('R6177 red ranges per patch', span.round(2))


def check(root, ffmpeg):
    palette = (root/'mount6175A/control-light/LampColor.bin').read_bytes()
    if len(palette) != 448 or any(palette[16:376]):
        raise ValueError('Invalid room control')
    baseline = repeat_trace(root, 6120, 'C', 2808, 0x2dd9)
    panel_sweep(root, ffmpeg, baseline)
    control = None
    for run, lab in ((6120, 'C'), (6120, 'Y'), (6175, 'A'), (6175, 'C'), (6175, 'Y')):
        rows = repeat_trace(root, run, lab, 2808, 0x2dd9, profile='C' if lab == 'A' else lab)
        if any(shade(rows[t]) != shade(baseline[t]) for t in range(190, 1110)):
            raise ValueError(f'{run} {lab} shade mismatch')
        frames = extract(root, ffmpeg, lab, run)
        score, adjusted, peak, area, spill = measures(frames, lab == 'Y')
        if not (np.all(peak[:, 30:32] >= 250) and np.all(peak[:, 32:] < 240)):
            raise ValueError(f'{run} {lab} highlight timing')
        if np.any(score[:, 30] <= .5) or np.any(score[:, 32:36] >= .5):
            raise ValueError(f'{run} {lab} unexpected crop timing')
        light = spill[:, :22].mean(1) - spill[:, 40:].mean(1)
        if lab == 'C':
            if np.any(score[:, 31] < .6) or np.any(light < 70):
                raise ValueError('Missing indoor wall illumination')
        elif np.any(score[:, 31] >= .5) or np.any(np.abs(light) > 1):
            raise ValueError(f'{run} {lab} background changed')
        if lab == 'A':
            control = score[:, 31]
        if run == 6175 and lab == 'Y' and np.any(abs(score[:, 31]-control) > .02):
            raise ValueError('Outdoor midpoint differs from the unlit room control')
        print(run, lab, 'score at +1', score[:, 31].round(3), 'midpoint', (score[:, 30:36] < .5).argmax(1),
              'adjusted', (adjusted[:, 30:36] < .5).argmax(1),
              'bright area at +1', area[:, 31].round(3),
              'spill', light.round(2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', required=True)
    check(**vars(parser.parse_args()))
