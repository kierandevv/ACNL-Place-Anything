"""Match isolated instrument attacks in the normal EUR WA Azahar mix."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_instrument_audio import whiten
from compare_instrument_pickup import SPAN, trial, analyze as pickup
from compare_pcm import RATE, align, isolated_ranges, read as pcm
from compare_receiver_audio import excerpt

# Approximate seconds to the first input update in the private recordings.
ORIGINS = {1820: (91.5, 91.5, 62.66, 62.87), 1825: (91.5, 91.5, 62.87, 62.87)}
SIZE = 8000


def locate(template, audio, center, radius):
    start = center-radius
    y = whiten(excerpt(audio, start, SIZE+2*radius))
    delay = align(template[:, None], y[:, None])
    clip = y[delay:delay+len(template)]
    score = template@clip/(np.linalg.norm(template)*np.linalg.norm(clip))
    return start+delay, score


def probe(reference, audio, center):
    ref = reference[:SIZE].astype(float)
    x = whiten(ref)
    index, score = locate(x, audio, center, round(.18*RATE))
    # A two-second gap leaves room after the previous 1.37 s ukulele.
    _, background = locate(x, audio, index-round(.42*RATE), round(.15*RATE))
    clip = excerpt(audio, index, SIZE)
    if not (score > .16 and score-background > .10):
        raise ValueError(f'Unclear note {score:.3f} over control {background:.3f}')
    # Project the second difference on each channel. The accompaniment
    # can bias individual estimates, so compare group medians separately.
    dx = np.diff(ref, n=2, axis=0)
    dy = np.diff(clip.astype(float), n=2, axis=0)
    gain = (dx*dy).sum(axis=0)/(dx*dx).sum(axis=0)
    return index, score, background, gain, np.count_nonzero((clip == 32767) | (clip == -32768))


def stereo(log):
    if (log[350][3] != 15 or log[559][3] != 6 or
            any(row[11] != 0 for row in log[377:]) or not all(row[6] for row in log[393:])):
        raise ValueError('Lost the nearby stereo track')


def extra(root, n, cue, controls):
    log = read(root/f'azdense{n}/user/sdmc/Vapecord/Pa1826.bin', 560+6*SPAN)
    stereo(log)
    audio = pcm(root/f'a1826{n}.pcm')
    for i, window in enumerate(isolated_ranges(audio, 48)):
        j, k = divmod(i, 8)
        t = 560+j*SPAN+540+55*k
        row = log[t+1]
        if log[t][15] != 1 or not row[8] or row[13] or row[14] != cue:
            raise ValueError('Missing solo note under stereo playback')
        controls.setdefault(row[5], audio[window])


def replay(root, n, run, item, controls):
    outside = n in 'CD'
    lead, count = (560, 3) if run == 1825 else (0, 6)
    log = read(root/f'azdense{n}/user/sdmc/Vapecord/Pa{run}.bin',
               lead+count*SPAN+(200 if lead else 0))
    if lead:
        stereo(log)
    origin = ORIGINS[run]['ABCD'.index(n)]
    audio = pcm(root/f'a{run}{n}.pcm')
    result = []
    for j in range(count):
        start = lead+j*SPAN
        for t, pitch in trial(log[start:start+SPAN], item, 8+4*j, outside, None):
            tick = start+t
            center = round((origin+tick*.033426)*RATE)
            if pitch not in controls:
                raise ValueError(f'{n} {tick} pitch {pitch} absent')
            index, score, background, gain, peaks = probe(controls[pitch], audio, center)
            result.append((tick, index, score, background, *gain, peaks))
    return np.array(result)


def analyze(root):
    banks = pickup(root)
    for pair, item, cue in (('AC', 0x2bed, 0x01000890), ('BD', 0x2ed6, 0x01000969)):
        controls = banks[item]
        for n in pair:
            extra(root, n, cue, controls)
        for run in ORIGINS:
            for n in pair:
                results = replay(root, n, run, item, controls)
                times = results[:, 1]/RATE
                gaps = np.diff(results[:, 0])*.033426
                if max(abs(np.diff(times)-gaps)) > .1:
                    raise ValueError('Unexpected spacing between attacks')
                gains = np.median(results[:, 4:6], axis=0)
                if not np.all(abs(gains-1) < .05) or results[:, 6].any():
                    raise ValueError('Check full-scale samples or median levels')
                print(f'R{run} {n} {len(results)} notes, weakest {min(results[:, 2]):.3f}, '
                      f'strongest control {max(results[:, 3]):.3f}, '
                      f'median levels {gains[0]:.4f} / {gains[1]:.4f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    analyze(parser.parse_args().root)
