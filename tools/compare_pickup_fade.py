"""Time a tabletop loop fade against the upper pickup cue in Azahar captures."""
import sys
from pathlib import Path

import numpy as np

from compare_pcm import RATE, align, isolated_ranges, read
from compare_receiver_audio import excerpt, match


def fade(mix, pickup, uninterrupted, house):
    count = 7 if house else 2  # Five room setup pickups precede the pair.
    top, base = isolated_ranges(mix, count)[-2:]
    cue = pickup[isolated_ranges(pickup, count)[-2]]
    if not 27*RATE < top.stop-top.start < 29*RATE or len(cue) >= RATE:
        raise ValueError('Missing toy or pickup')
    score, start = match(cue, mix, base.start/RATE-5.3, .5, 1)
    if score < .98:
        raise ValueError('Cannot locate upper shrink cue')
    t = round(start*RATE)
    motor = excerpt(mix, t-RATE, 2*RATE).astype(np.int32)
    motor[RATE:RATE+len(cue)] -= cue
    # The control delays pickup by two seconds. Match the motor before
    # the shrink starts, preserving both channels and the original gain.
    window = uninterrupted[isolated_ranges(uninterrupted, 1)[0]]
    k = align(motor[:RATE//2], window[-5*RATE:])
    control = excerpt(window[-5*RATE:], k, len(motor))
    diff = np.abs(motor-control).max(axis=1)
    changed = np.flatnonzero(diff > 1)
    if not len(changed) or changed[0] < RATE*.9 or changed[0] > RATE*1.1:
        raise ValueError('Unmatched motor or missing fade')
    if motor[-RATE//4:].any() or not control[-RATE//4:].any():
        raise ValueError('Unexpected tail')
    return int(changed[0])-RATE


def compare(house, town):
    if abs(house-town) > RATE*.005:
        raise ValueError(f'Motor fade drifted by {town-house} samples')


if __name__ == '__main__':
    root = Path(sys.argv[1])

    def track(run, case):
        return read(root / f'voice{run}{case}.pcm')

    for a, b in zip('ABUV', 'CDYZ'):
        control = track(2491, a)
        room = fade(track(2488, a), track(2489, a), control, True)
        before = fade(track(2488, b), track(2489, b), control, False)
        after = fade(track(2492, b), track(2489, b), control, False)
        print(a+b, room, before, after)
        compare(room, after)
        refused = track(2492, a)
        continued = refused[isolated_ranges(refused, 1)[0]]
        original = control[isolated_ranges(control, 1)[0]]
        if not np.array_equal(excerpt(continued, 25*RATE, 4*RATE),
                              excerpt(original, 25*RATE, 4*RATE)):
            raise ValueError('Motor interrupted by a refused pickup')
