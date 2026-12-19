"""Detect upper and floor pickup sounds in unfiltered EUR WA Azahar audio."""
from pathlib import Path
import sys

import numpy as np

from compare_motor_timing import elapsed
from compare_pcm import RATE, isolated_ranges, correlation
from compare_receiver_audio import match
from compare_table_motors import capture, cue


def check(root, run, lab):
    a, hands, pos, audio = capture(root, run, lab, 1600)
    if (not np.all(a[260:, 0] == 0x2b3c) or a[1259, 14] >= 48 or
            a[1350, 9] or not a[1350, 7] or a[-1, 7]):
        raise ValueError('Unexpected pickup order')
    for t, phase, clip in ((1264, 13, 166), (1421, 6, 37)):
        if not np.all(a[t:t+7, phase] == 6) or a[t+3, 4] != clip:
            raise ValueError('Missing animation')
        cue(pos, 0x1000951, t, t+7, base=phase == 6)
    cue(pos, 0x10007e8, 184, 1421, base=True)
    # R2489 isolated shrink before the final toy hold was corrected.
    cue(pos, 0x1000824, 444, 1265 if run == 2489 and lab in "CDYZ" else 1264)
    return a, hands, audio


def detect(ref, mix, centre, radius):
    score, time = match(ref, mix, centre, radius, 1)
    control, _ = match(ref, mix, time-2.5, .65, 1)
    start = round(time*RATE)
    if start+len(ref)+RATE > len(mix):
        raise ValueError('Truncated audio')
    x, y = (np.diff(s.astype(float), axis=0) for s in (ref, mix[start:start+len(ref)]))
    level = float(np.sum(x*y)/np.sum(x*x))
    return time, score, control, level


def analyse(root, lab):
    house = lab in 'ABUV'
    a, h, mix = check(root, 2501, lab)
    refs = []
    for run in (2489, 2502):
        _, _, audio = check(root, run, lab)
        refs.append([audio[s] for s in isolated_ranges(audio, 7 if house else 2)[-2:]])
    for i, (t, u) in enumerate(((1264, 1283), (1421, 1441))):
        shrink = detect(refs[0][i], mix, (134 if house else 105)+5.3*i, 2)
        expected = shrink[0]+elapsed(a, h, t, u)
        rustle = detect(refs[1][i], mix, expected, .08)
        yield shrink, rustle, rustle[0]-expected


def validate(result):
    shrink, rustle, error = result
    for _, score, control, level in (shrink, rustle):
        if not (score > .4 and score-control > .35 and .94 < level < 1.06):
            raise ValueError('Missing or masked pickup sound')
    if not abs(error) < .02:
        raise ValueError('Unexpected separation between pickup sounds')


def native(root, lab):
    p, r, _, sound = capture(root, 2503, lab, 1600)
    house = lab in 'ABUV'
    if (p[320, 15] != 2048 or p[330, 4] != 37 or
            np.any(r[285, 8:10] != 0x7ffe) or r[380, 8] != 0x2b3c or
            (not house and np.any(p[200:310, 9]))):
        raise ValueError('Missing native pickup')
    _, hands, solo = check(root, 2502, lab)
    if not np.all(r[[341, 600, 800, 1000, 1200], 5:8] == hands[1283, 5:8]) or not np.array_equal(
            hands[1283, 5:8], hands[1441, 5:8]):
        raise ValueError('Player moved')
    references = isolated_ranges(sound, 10 if house else 5)[-5:]
    ground = sound[references[0]].astype(float)
    for burst in isolated_ranges(solo, 7 if house else 2)[-2:]:
        ref = solo[burst].astype(float)
        if (len(ref) != len(ground) or min(correlation(ref, ground)) < .99999 or
                abs(np.linalg.norm(ref)/np.linalg.norm(ground)-1) > .015):
            raise ValueError('Rustle differs from native player sound')
    return [int(abs(sound[b]).max()) for b in references]


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for a, b in ('AC', 'BD', 'UY', 'VZ'):
        room, town = [check(root, 2489, letter)[2] for letter in (a, b)]
        for x, y in zip(isolated_ranges(room, 7)[-2:], isolated_ranges(town, 2)):
            if not np.array_equal(room[x], town[y]):
                raise ValueError('Isolated shrink changed')
    for lab in 'ABCDUVYZ':
        peaks = native(root, lab)
        for layer, result in zip(('upper', 'floor'), analyse(root, lab), strict=True):
            validate(result)
            shrink, rustle, error = result
            print(lab, layer, round(shrink[1], 3), round(rustle[1], 3),
                  round(1000*error, 2), peaks)
