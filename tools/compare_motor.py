"""Measure the mower motor in muted, private 32,728 Hz stereo captures."""
import argparse
from pathlib import Path

import numpy as np

from compare_pcm import RATE, correlation, read as pcm
from compare_turn_pickup import read
from compare_wheels import MOTOR, starts


def locate(reference, audio, rate=RATE):
    """Match a short attack, never aligning the tail separately."""
    query = np.diff(reference.astype(float), axis=0).mean(axis=1)
    query -= query.mean()
    energy = query @ query
    if not energy:
        raise ValueError('Silent reference')
    signal = np.diff(audio.astype(float), axis=0).mean(axis=1)
    n = len(query)
    peaks = []
    # Bounded FFT memory, including for longer recordings.
    size = 1 << (max(4*n, 2**18)-1).bit_length()
    template = np.fft.rfft(query, size).conj()
    for base in range(0, len(signal)-n+1, size-n+1):
        block = signal[base:base+size]
        dots = np.fft.irfft(np.fft.rfft(block, size)*template, size)[:len(block)-n+1]
        squares = np.r_[0, np.cumsum(block*block)]
        scores = dots/np.sqrt(energy*(squares[n:]-squares[:-n]).clip(min=1))
        while scores.size:
            i = int(scores.argmax())
            if scores[i] < .25:
                break
            peaks.append((float(scores[i]), base+i))
            scores[max(0, i-rate//2):i+rate//2+1] = 0
    found = []
    for _, pos in sorted(peaks, reverse=True):
        if all(abs(pos-other) > rate//2 for other in found):
            found.append(pos)
    return sorted(found)


def measure(reference, sample):
    """Require the expected phase and amplitude in each channel separately."""
    energy = (reference*reference).sum(axis=0)
    if not np.all(energy > 0) or sample.shape != reference.shape:
        raise ValueError('Incomplete or silent motor reference')
    gain = (sample*reference).sum(axis=0)/energy
    score = float(min(correlation(reference, sample)))
    # The attack fixes the alignment for the entire move. Even in a loud mix
    # the matching waveform must beat every circular shift, in both channels.
    phase = np.fft.irfft(np.fft.rfft(sample, axis=0)*np.fft.rfft(reference, axis=0).conj(),
                         len(reference), axis=0)
    if not np.all((gain > .65) & (gain < 1.35)) or not np.all(phase[0] > phase[1:].max(axis=0)):
        raise ValueError(f'Motor differs, channel gains {gain}, score {score:.3f}')
    return gain, score


def windows(audio, positions):
    n = round(1.2*RATE)
    if not positions or positions[-1]+n >= len(audio):
        raise ValueError('Missing motor window')
    return np.array([np.diff(audio[i:i+n+1].astype(float), axis=0) for i in positions])


def compare(root, run):
    if run == 1723:
        count, ticks = 1080, [354, 396, 438, 480, 569, 613, 827, 869]
    else:
        count, ticks = 1480, [354, 504, 954, 1104, 1254]
    control = pcm(root/'mow1715D.pcm')
    reference = control[-round(66.59*RATE):-round(66.14*RATE)]
    groups, lengths = [], []
    for lab in 'ABCD':
        rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', count)
        if [t for t, cue in starts(np.asarray(rows)) if cue == MOTOR] != ticks:
            raise ValueError(f'{run}{lab} game motor timing')
        lengths.extend(next(i-t for i in range(t+1, count) if rows[i][6] != MOTOR) for t in ticks)
        audio = pcm(root/f'mow{run}{lab}.pcm')
        positions = locate(reference, audio)
        if len(positions) != len(ticks):
            raise ValueError(f'{run}{lab} found {len(positions)} of {len(ticks)} motors')
        gaps = np.diff(positions)/RATE
        if np.max(abs(gaps/np.diff(ticks)*30-1)) > .15:
            raise ValueError(f'{run}{lab} sound spacing')
        groups.append(windows(audio, positions))
    house = np.median(np.vstack(groups[:2]), axis=0)
    town = np.vstack(groups[2:])
    print(f'R{run} handle range {min(lengths)}–{max(lengths)} updates')
    for start, end in ((0, .4), (.4, .8), (.8, 1.1), (1.1, 1.2)):
        cut = slice(round(start*RATE), round(end*RATE))
        gains, scores = zip(*(measure(house[cut], sample[cut]) for sample in town))
        print(f'{start:.1f}–{end:.1f}s gain {np.min(gains):.3f}–{np.max(gains):.3f}, '
              f'minimum correlation {min(scores):.3f}')
        for i, score in enumerate(scores):
            if score <= .12:
                print(f'Low correlation in {"CD"[i//len(ticks)]} at update {ticks[i%len(ticks)]}, review mix')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    for trial in (1723, 1724):
        compare(root, trial)
