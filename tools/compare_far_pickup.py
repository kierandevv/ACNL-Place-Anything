"""Check near/far pickup timing and detect both cues in muted Azahar PCM captures."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, read as pcm
from compare_wall_audio import bands, detect


def shrink(audio, start, seconds):
    # The shrink chirp sits below most of the rustle. Keep individual
    # frequency bins to distinguish it from room and town music.
    first = round(start*RATE)
    length = round(seconds*RATE)
    block = audio[first:first+length]
    if len(block) != length:
        raise ValueError('Incomplete recording')
    mono = block.astype(float).mean(axis=1)
    frames = np.lib.stride_tricks.sliding_window_view(mono, 512)[::80]
    return np.abs(np.fft.rfft(frames*np.hanning(512)))[:, 21:83]


def check(rows, item):
    for j in range(4):
        start = j*900+675
        trial = rows[start:start+80]
        if (trial[0][0] != item or trial[0][2] != 0x7ffe or trial[0][3] != 2048
                or trial[2][4] != 166+j % 2 or trial[4][2] != item or trial[61][9]
                or not trial[61][10]):
            raise ValueError(f'Unexpected pickup {j}')
        for cue, handles, onset in ((0x1000951, slice(7, 9), 4), (0x1000557, slice(11, 15), 23)):
            starts = [t for t, row in enumerate(trial) if cue in row[handles]
                      and cue not in rows[start+t-1][handles]]
            if starts != [onset]:
                raise ValueError(f'Pickup {j} cue {cue:08X} at {starts}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', type=Path)
    parser.add_argument('profiles', type=Path, nargs=4, help='U V Y Z trace directories')
    args = parser.parse_args()
    reference = pcm(args.captures/'a1286V.pcm')
    for name, folder, anchor in zip('UVYZ', args.profiles, (115, 115, 86.25, 86.25)):
        check(read(folder/'Pa1286.bin', 3600), 0x2f28 if name in 'UY' else 0x2df7)
        audio = pcm(args.captures/f'a1286{name}.pcm')
        for cue, features, offset, duration in (('shrink', shrink, -.881, .21),
                                                ('rustle', bands, -.35, .405)):
            template = features(reference, 145.206+offset, duration)
            for j in range(4):
                start = anchor+30.10*j+offset-.5
                score, gain = detect(template, features(audio, start, 1.5))
                control, level = detect(template, features(audio, start-3, 1.5))
                minimum = .9 if name in 'YZ' or cue == 'rustle' else .55
                if not (score >= minimum and .75 <= gain <= 1.4 and level < .6):
                    raise ValueError(f'{name} {j} {cue} missing or ambiguous in output')
                print(f'{name} {j} {cue} {score:.3f} {gain:.3f} control {control:.3f} {level:.3f}')


if __name__ == '__main__':
    main()
