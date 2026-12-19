"""Check R2485 mixed turns against R2486 fireplace and R2487 toy solos."""
import sys
from pathlib import Path

import numpy as np

from compare_pcm import RATE, align, isolated_ranges, read
from compare_receiver_audio import excerpt, match


def check(mix, fire, toy, reference, centre):
    for track in (mix, fire, toy):
        isolated_ranges(track, 1)
    score, onset = match(reference, mix, centre, 2, 1)
    if score < .9:
        raise ValueError('First turn missing')
    # Align once before either turn. Never adjust volume or realign mid-turn.
    start = round(onset * RATE) - 2 * RATE
    residual = excerpt(mix, start, 18 * RATE).astype(np.int32)
    for solo in (fire, toy):
        offset = align(mix[start:start+RATE//2], excerpt(solo, start-2*RATE, 4*RATE))
        residual -= excerpt(solo, start-2*RATE+offset, len(residual))
    active = np.flatnonzero(residual.any(axis=1))
    bursts = np.split(active, np.flatnonzero(np.diff(active) > RATE*.2) + 1)
    if len(bursts) != 2:
        raise ValueError('Unexpected audio after subtracting both loops')
    for burst, expected in zip(bursts, (2, 9.4)):
        length = int(burst[-1]-burst[0]+1)
        if abs(burst[0]/RATE-expected) > .2 or not 14206 <= length <= 14208:
            raise ValueError('Unexpected turn timing')
        quality, _ = match(reference, residual, burst[0]/RATE, .01, 1)
        if quality < .98:
            raise ValueError(f'Unexpected residual waveform {quality}')
        yield length, round(quality, 5)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    control = read(root / 'voice2480A.pcm')
    turn = control[isolated_ranges(control, 2)[0]]
    for label in 'ABCDUVYZ':
        tracks = [read(root / f'voice{run}{label}.pcm') for run in (2485, 2486, 2487)]
        print(label, list(check(*tracks, turn, 116 if label in 'ABUV' else 87)))
