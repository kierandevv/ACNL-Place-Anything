"""Check audible track changes in full-mix EUR WA Azahar recordings."""
import argparse
from pathlib import Path
import subprocess

import numpy as np

from compare_pcm import RATE, align, correlation
from check_stereo_controls import ROUTES, check_navigation


def audio(movie, ffmpeg):
    cmd = [ffmpeg, '-loglevel', 'quiet', '-i', str(movie), '-map', '0:a:0',
           '-ac', '2', '-ar', str(RATE), '-f', 's16le', 'pipe:1']
    data = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(data, dtype='<i2').reshape(-1, 2)


def songs(sound, rate=RATE):
    active = np.flatnonzero(sound.any(axis=1))
    intervals = np.split(active, np.flatnonzero(np.diff(active) > .15*rate)+1)
    selected = [int(a[0]) for a in intervals if len(a) and a[0] > 72*rate and a[-1]-a[0] >= rate]
    if len(selected) < 3:
        raise ValueError('Fewer than three indoor song excerpts')
    return selected[-3:]


def compare(room, town, rate=RATE):
    previous = None
    for index, onset in enumerate(songs(room, rate)):
        start = onset+int(.17*rate)
        n = rate//2
        x = room[start:start+2*n].astype(float)
        lo, hi = (64*rate, 85*rate) if previous is None else (previous+rate, previous+6*rate)
        pos = lo+align(x[:n], town[lo:hi])
        y = town[pos:pos+2*n].astype(float)
        if len(x) != 2*n or len(y) != 2*n:
            raise ValueError('Incomplete audio')
        attack, check = correlation(x[:n], y[:n]), correlation(x[n:], y[n:])
        gain = (x*y).sum(axis=0)/(x*x).sum(axis=0)
        if (min(attack) < .4 or min(check) < .85 or max(abs(gain-1)) > .05 or
                not np.isfinite([attack, check, gain]).all()):
            raise ValueError(f'Inconclusive song {index} at {pos} ({attack}, {check}, {gain})')
        previous = pos
        yield pos, min(attack), min(check), *gain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', required=True)
    args = parser.parse_args()
    print('room,town,pair,song,town sample,alignment min,check min,left gain,right gain')
    for case in (1, 4, 5):
        source, target = ROUTES[case]
        for i, pair in enumerate(('AU', 'BV', 'CY', 'DZ')):
            check_navigation(args.root, case, i)
            room, town = [audio(args.root/f'azdense{lab}/turn{run}.mkv', args.ffmpeg)
                          for lab, run in zip(pair, (source, target))]
            for song, (pos, *values) in zip((0, 2, 0), compare(room, town), strict=True):
                print(source, target, pair, song, pos, *(f'{v:.4f}' for v in values), sep=',')


if __name__ == '__main__':
    main()
