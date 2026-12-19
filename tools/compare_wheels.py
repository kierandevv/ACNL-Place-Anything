"""Compare private EUR WA wheel, movement and motor captures on Azahar."""
import argparse
from pathlib import Path

import numpy as np

from compare_pcm import RATE, read as pcm
from compare_receiver_audio import match
from compare_turn_pickup import read

MOTOR, SLIDE, TURN = 0x1000876, 0x10007d8, 0x10007da
TAPE = 0x10008a8
CUES = {0x2ed4: TAPE, 0x2b32: MOTOR, 0x2b38: 0x1000877, 0x2b3b: 0x1000878, 0x2cec: 0x10008a6}


def capture(root, run, lab):
    size = 1480 if run == 1716 else 1100
    folder = root / f'azdense{lab}/user/sdmc/Vapecord'
    frames = np.array(read(folder/f'Pa{run}.bin', size), dtype='<u4')
    extra = np.fromfile(folder/f'Mow{run}.bin', dtype='<u4').reshape(size, 64)
    # The tricycle has a roller cue but no skeletal controller in either scene.
    if not frames[300:, 9].all() or not np.array_equal(extra[300:, 24] != 0, frames[300:, 0] != 0x2cec):
        raise ValueError(f'Missing actor or controller in {run}{lab}')
    return frames[300:], extra[300:, 40:42].copy().view('<f4')


def starts(frames):
    return [(i, cue) for i, cue in enumerate(frames[:, 6])
            if cue and (not i or frames[i-1, 6] != cue)]


def pair(root, run, inside, outside):
    a, wheel = capture(root, run, inside)
    b, actual = capture(root, run, outside)
    if not np.array_equal(a[:, [0, 3, 4, 12, 13, 15]], b[:, [0, 3, 4, 12, 13, 15]]):
        raise ValueError('Item, player clip, facing, yaw, motion or input mismatch')
    if not np.array_equal(wheel, actual):
        raise ValueError('Wheel frame or speed mismatch')
    for col in (10, 11):
        p, q = (rows[:, col].copy().view('<f4') for rows in (a, b))
        if not np.allclose(p-p[0], q-q[0], atol=0.0001, rtol=0):
            raise ValueError('Actor path mismatch')
    item = a[0, 0]
    cue = CUES[item]
    if run == 1718:
        expected = {'A': [SLIDE, SLIDE], 'B': [SLIDE, SLIDE],
                    'U': [SLIDE, TAPE], 'V': [TAPE, SLIDE]}[inside]*2
    elif run == 1719:
        expected = [TURN, SLIDE, SLIDE, TURN]
        if inside in 'AB':
            if item != 0x2ed4:
                raise ValueError('Missing rotated liner')
            expected[2] = TAPE
    elif run == 1714:
        expected = [TURN, SLIDE, SLIDE, TURN]
    elif run == 1716:
        expected = [cue, cue, TURN, TURN, cue, cue, cue]
    elif (run == 1712 and inside in 'UV') or (run == 1715 and inside == 'A'):
        expected = [SLIDE]*4
    else:
        expected = [cue]*4
    events = starts(a)
    if starts(b) != events or [c for _, c in events] != expected:
        raise ValueError(f'Wrong sound starts in {run}{outside}')
    if MOTOR in expected and not {-1.0, 1.0}.issubset(set(actual[:, 1])):
        raise ValueError('Missing wheel direction')
    return len(events), expected.count(MOTOR)


def audio(root):
    # Fixed offsets from the ends of the four original PCM extracts.
    # Compare the same outdoor motor against four indoor moves and a side control.
    town = pcm(root/'mow1715D.pcm')
    scores = []
    for lab in 'BA':
        room = pcm(root/f'mow1715{lab}.pcm')
        for seconds in (77.75, 72.23, 66.59, 60.94):
            ref = town[-round(seconds*RATE):-round((seconds-0.45)*RATE)]
            for j in range(4):
                score, _ = match(ref, room, len(room)/RATE-67.25+5.15*j, 2.4, 1)
                if (lab == 'B' and score < .45) or (lab == 'A' and score > .15):
                    raise ValueError(f'Motor audio or side control mismatch in {lab}')
                scores.append(score)
    print(f'Motor minimum {min(scores[:16]):.3f}, side control maximum {max(scores[16:]):.3f}')


def compare(root):
    for lab in 'CD':
        rows, wheel = capture(root, 1711, lab)
        if [c for _, c in starts(rows)] != [SLIDE]*4 or wheel.any():
            raise ValueError('Missing pre-fix failure')
    for lab in 'YZ':
        rows, wheel = capture(root, 1717, lab)
        if [c for _, c in starts(rows)] != [SLIDE]*4 or wheel.any():
            raise ValueError('Missing tape liner baseline')
    results = [pair(root, run, *labs) for run in (*range(1712, 1717), 1718, 1719)
               for labs in ('AC', 'BD', 'UY', 'VZ') if run != 1715 or labs in ('AC', 'BD')]
    print(f'{sum(n for n, _ in results)} paired moves, {sum(m for _, m in results)} motor starts')
    audio(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
