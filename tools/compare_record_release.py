"""Check isolated phonograph Stop, song changes and pickup on EUR WA."""
from pathlib import Path
import sys

import numpy as np

from compare_pcm import RATE, isolated_ranges, read as pcm
from compare_display import blocks
from compare_drag import value
from compare_selector import player_models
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
    return [sound[s] for s in isolated_ranges(sound, count)]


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


def repeated_pickup(rows, sound, phase, timed):
    durations = []
    for i, clip in enumerate(windows(sound, 4)):
        cycle = rows[900*i:900*(i+1)]
        if (cycle[675][2] != 0x7ffe or cycle[676][2] != 0x2c46
                or any(r[5] != 7 or not r[7] for r in cycle[433:683])
                or [r[5] for r in cycle[683:690]] != [8]*6 + [0]
                or any(r[15] != 0x1000867 for r in cycle[433:690]) or cycle[690][15]):
            raise ValueError('Unexpected pickup or playback timing')
        if timed:
            times = [(r[0] << 32 | r[3])/268123480 for r in cycle[683:691]]
            if not np.allclose(np.diff(times), .033426, atol=.0001):
                raise ValueError('Unexpected release update spacing')
        # Compare on the attack timeline. Never align the quiet end separately.
        for region in (slice(200000, 270000), slice(274000, 277000)):
            if not np.array_equal(clip[region], phase[region]):
                raise ValueError('Loop phase or level changed')
        frames, _ = measure(clip, True, (.17, .26))
        durations.append((len(clip)-frames, len(clip), frames))
    return durations


def mixer(rows, fade, mechanical):
    """Check mixer reads, since the shared object's cached fields can differ."""
    for i in range(fade-1, fade+7-int(not mechanical)):
        r = rows[i]
        expected = (1., 0.) if i < fade+int(mechanical) else (.01253, -1.)
        if (r[8] != rows[i-1][8]+1 or
                not np.allclose([value(r[9]), value(r[10])], expected, atol=.00001, rtol=0)):
            raise ValueError(f'Wrong mixer volume, pan or update count at {i}')


def pickup_mix(root, profile):
    rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa1739.bin', 1800)
    mechanical = profile in 'AB'
    for start in (0, 900):
        cycle = rows[start:start+900]
        if (cycle[675][2] != 0x7ffe or cycle[676][2] != 0x2c46
                or [r[5] for r in cycle[682:690]] != [7]+[8]*6+[0]
                or not cycle[682][7] or cycle[690][7]):
            raise ValueError('Missing pickup during active playback')
        mixer(cycle, 683, mechanical)
    clips = windows(pcm(root/f'mow1739{profile}.pcm'), 2 if mechanical else 4)
    if mechanical:
        return [measure(clip, True, (.19, .21)) for clip in clips]
    # Song 0 includes a rest before its final phrase.
    if any(len(c) != 249221 for c in clips[::2]):
        raise ValueError('Song missing or truncated')
    return [measure(clip, True, (.15, .18), 500) for clip in clips[1::2]]


if __name__ == '__main__':
    root = Path(sys.argv[1])
    profiles = [root / f'azdense{lab}/user/sdmc/Vapecord' for lab in 'BADC']
    player_models(profiles, 'Pa1740.bin')
    for folder in profiles:
        for rows in blocks((folder/'Pa1740.bin').read_bytes()):
            mixer(rows, 638, False)
    print('26 paired music player pickups passed')
    phase = windows(pcm(root/'mow1731A.pcm'), 2)[1]
    for profile in 'ABCD':
        print(profile, 'corrected mixer', pickup_mix(root, profile))
        rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa1729.bin', 1660)
        print(profile, check(rows, pcm(root / f'mow1729{profile}.pcm'), profile in 'CD'))
        rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa1731.bin', 2020)
        print(profile, 'change, pickup', handoff(rows, pcm(root / f'mow1731{profile}.pcm'),
                                                 profile in 'CD'))
        for run in (1734, 1735):
            rows = read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa{run}.bin', 3600)
            print(run, profile, repeated_pickup(rows, pcm(root/f'mow{run}{profile}.pcm'),
                                                phase, run == 1735))
