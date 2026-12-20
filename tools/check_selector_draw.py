"""Measure the selector renderer on paired, private EUR WA traces."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import subprocess

from check_selector_cues import check
from check_stereo_menu import ITEMS, capture


def pages(path, ffmpeg, seconds=42):
    """Count exact lower-screen RGB frames. The selector covers the frame marker."""
    frames = Counter()
    size = 320*240*3
    cmd = [ffmpeg, '-loglevel', 'error', '-ss', '70', '-i', str(path), '-t', str(seconds),
           '-filter:v', 'crop=320:240:40:240', '-fps_mode', 'passthrough',
           '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while frame := proc.stdout.read(size):
            if len(frame) != size:
                raise ValueError('Incomplete screen capture')
            frames[sha256(frame).digest()] += 1
        if proc.wait():
            raise ValueError('Screen capture decode failed')
    return {key for key, count in frames.items() if count >= 100}


def measure(rows, first, last, prompt):
    if any((r[61] & 0xffff) != 1+(prompt << 8) for r in rows[first:last+1]):
        raise ValueError('Wrong selector page')
    start, end = rows[first], rows[last]
    draws = end[59]-start[59]
    if draws <= 0:
        raise ValueError('Missing drawing counter')
    update = ((end[57]-start[57]) & 0xffffffff)/(last-first)
    draw = ((end[58]-start[58]) & 0xffffffff)/draws
    return update/268123.48, draw/268123.48


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', required=True)
    args = parser.parse_args()
    for i, lab in enumerate('UV'):
        before, after = [capture(args.root, v, lab, ITEMS[i]) for v in (6042, 6056)]
        check(before[0], after[0])
        a, b = [pages(path, args.ffmpeg) for _, path in (before, after)]
        if a != b or len(a) < 5:
            raise ValueError(f'{lab} settled screens differ')
        for start, end, prompt in ((350, 420, 0), (530, 650, 1), (790, 910, 3)):
            old, new = [measure(rows, start, end, prompt) for rows, _ in (before, after)]
            print(f'{lab} page {prompt} update {old[0]:.3f} to {new[0]:.3f} ms, '
                  f'draw {old[1]:.3f} to {new[1]:.3f} ms')
    # Match the three longest-held early pages before the random song choice.
    for i, lab in enumerate('UVYZ'):
        before, after = [capture(args.root, v, lab, ITEMS[i]) for v in (5944, 6098)]
        check(before[0], after[0])
        a, b = [pages(path, args.ffmpeg, 16) for _, path in (before, after)]
        if a != b or len(a) < 3:
            raise ValueError(f'{lab} early screens differ')
        update, draw = measure(after[0], 350, 420, 0)
        print(f'{lab} list update {update:.3f} ms, draw {draw:.3f} ms')


if __name__ == '__main__':
    main()
