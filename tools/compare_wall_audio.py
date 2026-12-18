"""Check 2F26 end cues against no-tap controls from the R1219 Azahar recordings."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, read as pcm


def bands(audio, start, seconds):
    first = round(start*RATE)
    length = round(seconds*RATE)
    block = audio[first:first+length]
    if len(block) != length:
        raise ValueError('Incomplete recording')
    mono = block.astype(float).mean(axis=1)
    frames = np.lib.stride_tricks.sliding_window_view(mono, 512)[::80]
    spectrum = np.abs(np.fft.rfft(frames*np.hanning(512)))
    # The ending has a broadband high-frequency component. Match its
    # envelope across bands to tolerate changes in pitch and background.
    spectrum[:, :64] = 0
    return np.sqrt((spectrum[:, 4:244].reshape(len(frames), 30, 8)**2).mean(axis=2))


def detect(reference, window):
    views = np.lib.stride_tricks.sliding_window_view(window, len(reference), axis=0).swapaxes(1, 2)
    energy = np.sum(reference**2)
    if not energy:
        raise ValueError('Silent reference')
    gain = np.sum(views*reference, axis=(1, 2))/energy
    score = gain*np.sqrt(energy/(np.sum(views**2, axis=(1, 2))+1))
    peak = np.argmax(score)
    return score[peak], gain[peak]


def check(rows, control):
    cue = 0x1000978
    starts = [k for k in range(1, len(rows)) if cue in rows[k][7:9] and cue not in rows[k-1][7:9]]
    if starts != ([] if control else list(range(570, 1800, 170))):
        raise ValueError('Unexpected activation schedule')
    if (any(r[0] != 0x2f26 or not r[9] or r[2] != 0x7ffe for r in rows[530:1900])
            or rows[1950][2] != 0x2f26):
        raise ValueError('Display or pickup mismatch')
    return [next(i-t for i in range(t+1, 1900) if cue not in rows[i][7:9]) for t in starts]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', type=Path)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D trace directories')
    args = parser.parse_args()
    reference = bands(pcm(args.captures/'a1219A.pcm'), 113.29, .35)
    for name, profile, anchor in zip('ABCD', args.profiles, (113.50, 113.47, 84.50, 84.77)):
        control = name in 'BD'
        lengths = check(read(profile/'Pa1219.bin', 2120), control)
        audio = pcm(args.captures/f'a1219{name}.pcm')
        scores = []
        for i in range(8):
            centre = anchor+i*170*.03343
            score, gain = detect(reference, bands(audio, centre-.45, 1))
            if control:
                if score > .8 or gain > .2:
                    raise ValueError(f'{name} unexpected sound in control {i}')
            elif score < .9 or not .85 <= gain <= 1.15:
                raise ValueError(f'{name} missing or changed ending {i}')
            scores.append(score)
        print(f'{name} handles {lengths}, similarity {min(scores):.3f} to {max(scores):.3f}')


if __name__ == '__main__':
    main()
