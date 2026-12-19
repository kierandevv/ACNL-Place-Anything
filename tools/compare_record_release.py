"""Check the isolated R1729 phonograph Stop controls on EUR WA."""
from pathlib import Path
import sys

import numpy as np

from compare_pcm import RATE, read as pcm
from compare_turn_pickup import read


def measure(sound, reference):
    left, right = (np.flatnonzero(channel) for channel in sound.T)
    if not len(left) or not len(right) or abs(left[0] - right[0]) > 1:
        raise ValueError('Missing stereo attack')
    frames = int(left[-1] - right[-1])
    if not reference:
        if frames:
            raise ValueError('Unexpected single-channel tail')
        return 0, 0
    tail = sound[right[-1]+1:, 0].astype(float)
    if not .15 * RATE <= frames <= .20 * RATE or not 0 < abs(tail).max() < 50:
        raise ValueError('Unexpected record release length or peak')
    return frames, int(abs(tail).max())


def check(rows, sound, reference):
    for stop in (530, 730, 930):
        end = stop + (7 if reference else 3)
        if ([r[5] for r in rows[stop-1:stop+7]] != [7] + [8]*6 + [0]
                or any(r[15] != 0x1000867 for r in rows[stop-1:end])
                or rows[end][15]):
            raise ValueError(f'Unexpected sequence or cue at {stop}')
    active = np.flatnonzero(sound.any(axis=1))
    # Discard the short boot sound before the private filter takes effect.
    bursts = np.split(active, np.flatnonzero(np.diff(active) > .3 * RATE) + 1)
    plays = [b for b in bursts if len(b) and b[0] > 15 * RATE]
    if len(plays) != 3 or len(sound) - plays[-1][-1] < RATE:
        raise ValueError('Expected three complete playback windows')
    result = []
    for b in plays:
        clip = sound[b[0]:b[-1]+1]
        if not 2.9 * RATE < len(clip) < 3.6 * RATE:
            raise ValueError('Unexpected playback duration')
        result.append(measure(clip, reference))
    return result


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for profile in 'ABCD':
        rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa1729.bin', 1660)
        print(profile, check(rows, pcm(root / f'mow1729{profile}.pcm'), profile in 'CD'))
