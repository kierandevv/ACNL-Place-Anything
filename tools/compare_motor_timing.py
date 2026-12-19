"""Compare recorded motor fades against game time and delayed controls."""
from pathlib import Path
import sys

import numpy as np

from compare_table_motors import capture, cue, heights, pickup, MIXER, TOY, PAIRS, SPAN, SUPPORTS
from compare_pcm import RATE, isolated_ranges


def elapsed(a, hands, start, stop):
    def stamp(t):
        return int(hands[t, 2]) << 32 | int(a[t, 2])
    return (stamp(stop)-stamp(start))/268123480


def repeats(root, lab):
    a, hands, pos, audio = capture(root, 2498, lab, SPAN*6)
    for i, play in enumerate(isolated_ranges(audio, 6)):
        part = slice(i*SPAN, (i+1)*SPAN)
        p, h, data = a[part], hands[part], pos[part]
        item = MIXER if i < 3 else TOY
        pickup(p, h, data, item, 0x300b, 714, 841, 9)
        if not np.all(p[:, 0] == 0x300b) or p[530, 14] >= 48:
            raise ValueError('Missing or incorrect support')
        if item == MIXER:
            cue(data, 0x1000826, 546, 714)
            duration = elapsed(p, h, 546, 714)
        else:
            cue(data, 0x1000824, 444, 714)
            t = 498 if i == 5 else 482
            if p[t-12, 15] != 2:
                raise ValueError('Incorrect B input')
            duration = elapsed(p, h, 444, t)
        yield audio[play], duration, data.view('<f4')[:, 22]


def gain_steps(gain, start):
    expected = .3125 + np.arange(9)*.0859375
    if not np.array_equal(gain[start-1:start+8], expected):
        raise ValueError('Unexpected volume ramp')


def first_change(wave, control, event):
    if len(control) < len(wave) or len(wave) < (event+.1)*RATE:
        raise ValueError('Short reference or test window')
    delta = np.max(np.abs(control[:len(wave)].astype(int)-wave), axis=1)
    changed = np.flatnonzero(delta > 2)
    if not len(changed):
        raise ValueError('Missing audio transition')
    return changed[0]/RATE-event


def controls(root, lab):
    a, hands, pos, audio = capture(root, 2500, lab, SPAN*2)
    plays = isolated_ranges(audio, 2)
    for i, item in enumerate((MIXER, TOY)):
        part = slice(i*SPAN, (i+1)*SPAN)
        if not np.all(a[part, 0] == 0x300b) or a[part][530, 14] >= 48:
            raise ValueError('Missing control attachment')
        pickup(a[part], hands[part], pos[part], item, 0x300b, 774, 881, 9)
    cue(pos[:SPAN], 0x1000826, 546, 774)
    cue(pos[SPAN:], 0x1000824, 444, 774)
    gain_steps(pos[SPAN:].view('<f4')[:, 22], 522)
    return [audio[play] for play in plays]


def mixer_offset(audio, duration):
    # Duration comes from the game clock between first hold and shrink.
    # PCM includes onset latency and the final decay, so this is a difference
    # between durations, not the absolute time the motor takes to stop.
    return len(audio)/RATE-duration


def mixer_sweep(root):
    for column, pair in enumerate(PAIRS):
        run = 2497 if column == 2 else 2494
        for lab in pair:
            p, h, _, _ = capture(root, run, lab, SPAN*5)
            for support, (wave,) in heights(root, MIXER, run, column, lab):
                start = SPAN*SUPPORTS[column::4].index(support)
                duration = elapsed(p, h, start+546, start+714)
                yield support, lab, mixer_offset(wave, duration)


def results(root):
    for pair in PAIRS:
        for lab in pair:
            mixer, toy = controls(root, lab)
            for i, (x, event, gain) in enumerate(repeats(root, lab)):
                if i < 3:
                    yield lab, 'mixer', first_change(x, mixer, event)
                else:
                    gain_steps(gain, 498 if i == 5 else 482)
                    yield lab, 'toy', first_change(x, toy, event)


def validate(root):
    sweep = list(mixer_sweep(root))
    if len(sweep) != 38:
        raise ValueError('Incomplete mixer sweep')
    offsets = [1000*v for _, _, v in sweep]
    print(f'Mixer duration residual across supports {min(offsets):.2f} to {max(offsets):.2f} ms')
    for (a, _, x), (b, _, y) in zip(sorted(sweep)[::2], sorted(sweep)[1::2]):
        if a != b or abs(x-y) > .006:
            raise ValueError('Mixer tail drift')
    rows = list(results(root))
    for name in ('mixer', 'toy'):
        for scene, labs in [('house', 'ABUV'), ('town', 'CDYZ')]:
            samples = [1000*d for lab, kind, d in rows if kind == name and lab in labs]
            if len(samples) != 12 or min(samples) < -45 or max(samples) > -29:
                raise ValueError(f'Unexpected {name} fade timing in {scene}')
            print(f'{scene} {name} transition residual {min(samples):.2f} to {max(samples):.2f} ms')


if __name__ == '__main__':
    validate(Path(sys.argv[1]))
