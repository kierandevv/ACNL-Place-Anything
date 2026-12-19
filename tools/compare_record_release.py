"""Check the isolated R1729 and R1731 phonograph controls on EUR WA."""
from pathlib import Path
import sys

import numpy as np

from compare_pcm import RATE, read as pcm
from compare_drag import value
from compare_turn_pickup import read


def measure(sound, reference, bounds=(.15, .20), peak_limit=50):
    left, right = (np.flatnonzero(channel) for channel in sound.T)
    if not len(left) or not len(right) or abs(left[0] - right[0]) > 1:
        raise ValueError('Missing stereo attack')
    frames = int(left[-1] - right[-1])
    if not reference:
        if frames:
            raise ValueError('Unexpected single-channel tail')
        return 0, 0
    tail = sound[right[-1]+1:, 0].astype(float)
    if not bounds[0] * RATE <= frames <= bounds[1] * RATE or not 0 < abs(tail).max() < peak_limit:
        raise ValueError('Unexpected record release length or peak')
    return frames, int(abs(tail).max())


def windows(sound, count):
    active = np.flatnonzero(sound.any(axis=1))
    # Discard the short boot sound before the private filter takes effect.
    bursts = np.split(active, np.flatnonzero(np.diff(active) > .3 * RATE) + 1)
    plays = [b for b in bursts if len(b) and b[0] > 15 * RATE]
    if len(plays) != count or len(sound) - plays[-1][-1] < RATE:
        raise ValueError(f'Expected {count} complete playback windows')
    return [sound[b[0]:b[-1]+1] for b in plays]


def check(rows, sound, reference):
    for stop in (530, 730, 930):
        end = stop + (7 if reference else 3)
        if ([r[5] for r in rows[stop-1:stop+7]] != [7] + [8]*6 + [0]
                or any(r[15] != 0x1000867 for r in rows[stop-1:end])
                or rows[end][15]):
            raise ValueError(f'Unexpected sequence or cue at {stop}')
    result = []
    for clip in windows(sound, 3):
        if not 2.9 * RATE < len(clip) < 3.6 * RATE:
            raise ValueError('Unexpected playback duration')
        result.append(measure(clip, reference))
    return result


def ownership(rows, near_change):
    off = 0xffffffff
    first, second = rows[693][6], rows[1139][6]
    if off in (first, second) or first == second:
        raise ValueError('Expected two sources')
    for begin, fade, song, source, cue, tail in (
            (693, 1115, 0, first, 0x1000867, 7 if near_change else 3),
            (1139, 1495, 3, second, 0x1000869, 3 if near_change else 7),
            (1519, 1768, 0, first, 0x1000867, 1 if near_change else 7)):
        handle = rows[begin][7]
        if not handle or any(r[4:8] != (song, 7, source, handle) or r[15] != cue
                             for r in rows[begin:fade]):
            raise ValueError(f'Wrong continuous playback at {begin}')
        if ([r[5] for r in rows[fade:fade+7]] != [8]*6 + [0]
                or any(r[15] != cue for r in rows[fade:fade+tail])
                or rows[fade+tail][15]):
            raise ValueError(f'Unexpected handoff at {fade}')
    if (rows[1760][2] != 0x7ffe or any(r[2] != 0x2c46 for r in rows[1761:])
            or any(r[4:8] != (off, 0, off, 0) or r[15] for r in rows[1775:])):
        raise ValueError('Pickup failed or another source resumed')


def handoff(rows, sound, near_change):
    ownership(rows, near_change)
    for frame in (1118, 1498, *range(1768, 1774)):
        near = near_change if frame == 1118 else not near_change
        expected = (-240, .01253, -1) if near else (-304, 0, -1)
        actual = [value(rows[frame][j]) for j in (8, 12, 13)]
        if not np.allclose(actual, expected, atol=.00001, rtol=0):
            raise ValueError(f'Unexpected position, gain or pan at {frame}')
    change, pickup = windows(sound, 2)
    if not (13.8*RATE < len(change) < 14.8*RATE and 8*RATE < len(pickup) < 9*RATE):
        raise ValueError('Unexpected handoff duration')
    return (measure(change, near_change, (.13, .22), 80),
            measure(pickup, not near_change, (.17, .26), 80))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for profile in 'ABCD':
        rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa1729.bin', 1660)
        print(profile, check(rows, pcm(root / f'mow1729{profile}.pcm'), profile in 'CD'))
        rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa1731.bin', 2020)
        print(profile, 'change, pickup', handoff(rows, pcm(root / f'mow1731{profile}.pcm'),
                                                 profile in 'CD'))
