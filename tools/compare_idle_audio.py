"""Check isolated and player-triggered audio after camera idle in EUR WA Azahar."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, align, correlation, read as pcm

DIRECT = (640, 713, 798, 864, 965, 1044, 1115, 1216)
# Approximate seconds of update zero in these captures. The last step
# aligns the actual waveform within one second of each predicted start.
ZERO = dict(A=91.55, B=91.54, C=62.78, D=62.89)
UNITY = 0x3f800000
WIDTH = 7800


def events(rows, model, fixed, town):
    base = {0x3015: 0x100098c, 0x2ca4: 0x1000960}[model]
    if (any(r[0] != model for r in rows) or rows[330][2] != model
            or rows[3371][2] != model or rows[-1][2] != model
            or any(r[2] != 0x7ffe or r[13] != 2 for r in rows[640:3280])):
        raise ValueError('Missing Display, actor or pickup')
    ticks = []
    for i in range(640, 3360):
        row = rows[i]
        if fixed and ((row[4] >> 8) & 255 != int(not town)):
            raise ValueError(f'Wrong camera flag at {i}')
        if row[6] and row[6] != rows[i-1][6]:
            if row[6] != base + len(ticks) % 2:
                raise ValueError(f'Unexpected sound at {i}')
            ticks.append(i)
        if row[6] and (fixed or not town) and row[15] != UNITY:
            raise ValueError(f'Attenuated centred cue at {i}')
    if len(ticks) != 24 or tuple(ticks[:8]) != DIRECT:
        raise ValueError('Expected eight calibration and sixteen service cues')
    for i, length in enumerate((1, 5, 12, 17) * 2):
        start = 1360 + i*240
        first, last = ticks[8+2*i:10+2*i]
        if (first != start+max(2, length)+(3 if model == 0x3015 else 2)
                or not first < last < start+240 or rows[first][14] != 15
                or rows[start+239][14] != 6):
            raise ValueError(f'Unexpected interaction at {start}')
    return ticks


def project(reference, search):
    """Match on sharp edges to reduce bleed from unrelated music and speech."""
    x = np.diff(reference.astype(float), n=2, axis=0)
    y = np.diff(search.astype(float), n=2, axis=0)
    offset = align(x, y)
    excerpt = y[offset:offset+len(x)]
    score = correlation(x, excerpt)
    gain = (x*excerpt).sum(axis=0) / (x*x).sum(axis=0)
    return offset, score, gain


def matches(recording, ticks, profile, reference):
    gains, tails = [], []
    times = []
    for tick in ticks:
        start = round((ZERO[profile] + tick * .03343 - 1) * RATE)
        window = recording[start:start + 2*RATE + WIDTH]
        if len(window) != 2*RATE + WIDTH:
            raise ValueError('Truncated audio window')
        offset, score, gain = project(reference, window)
        if score.mean() < .20 or np.any(gain <= 0):
            raise ValueError(f'{profile} {tick} weak cue match {score}')
        tails.append(window[offset+15000:offset+19000])
        if len(tails[-1]) != 4000:
            raise ValueError('Incomplete late window')
        times.append(offset)
        gains.append(gain)
    if max(times) - min(times) > RATE * .3:
        raise ValueError('Inconsistent cue timing')
    return np.array(gains), np.array(tails)


def late_levels(room, town):
    """Compare unused Bellpoint windows against the median of direct plays."""
    template = np.median(np.concatenate((room[:4], town[:4])), axis=0)
    ref = np.diff(template, n=2, axis=0)
    levels = []
    for group in (room, town):
        samples = np.diff(group[4:], n=2, axis=1)
        values = (samples*ref).sum(axis=(1, 2)) / (ref*ref).sum()
        if not np.all(np.isfinite(values)) or np.min(values) < .1:
            raise ValueError('Missing Bellpoint tail')
        levels.append(values)
    ratio = np.median(levels[1]) / np.median(levels[0])
    if abs(ratio-1) > .15:
        raise ValueError('Unequal Bellpoint tails')
    return ratio


def check_gain(before, house, town):
    # The first pre-fix excerpt supplied the template. Compare later idle
    # cues and the first interaction against the seven subsequent taps.
    ratios = []
    for group in (before, house, town):
        baseline = np.median(group[5:], axis=0)
        ratios.append(np.vstack((group[2:4].mean(axis=0), group[4])) / baseline)
    old, room, new = ratios
    relative = np.median(town[4:], axis=0) / np.median(house[4:], axis=0)
    if not np.isfinite(ratios).all() or not np.isfinite(relative).all():
        raise ValueError('Invalid level')
    if not np.all((old[0] > .68) & (old[0] < .78)):
        raise ValueError('Missing pre-fix idle attenuation')
    if any(np.any(np.abs(r-1) > .10) for r in (room, new, relative)):
        raise ValueError(f'Unmatched idle, first tap or service level {room}, {new}, {relative}')
    return old, new, relative


def compare(folder, profiles, model, house, town):
    clips, ticks = {}, {}
    for run, key in ((951, town), (953, house), (953, town)):
        rows = read(profiles[key] / f'Pa{run}.bin', 3520)
        ticks[run, key] = events(rows, model, run == 953, key == town)
        clips[run, key] = pcm(folder / f'a{run}{key}.pcm')
    if ticks[953, house] != ticks[953, town]:
        raise ValueError('Unmatched service cue starts')
    for j, name in enumerate(('open', 'close')):
        origin = round((ZERO[town] + DIRECT[j] * .03343) * RATE)
        ref = clips[951, town][origin:origin + WIDTH]
        groups = [matches(clip, ticks[run, key][j::2], key, ref)
                  for (run, key), clip in clips.items()]
        old, new, ratio = check_gain(*(gains for gains, tails in groups))
        if model == 0x2ca4:
            late = late_levels(groups[1][1], groups[2][1])
            print(f'Bellpoint {name} late town/room {late:.3f}')
        print(f'{model:04X} {name} idle {old[0].round(3)} -> {new[0].round(3)}, '
              f'first {old[1].round(3)} -> {new[1].round(3)}, town/room {ratio.round(3)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D Vapecord folders')
    args = parser.parse_args()
    profiles = dict(zip('ABCD', args.profiles))
    compare(args.audio, profiles, 0x3015, 'B', 'D')
    compare(args.audio, profiles, 0x2ca4, 'A', 'C')


if __name__ == '__main__':
    main()
