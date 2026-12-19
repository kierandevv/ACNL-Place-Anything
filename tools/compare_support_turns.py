"""Verify oil lamp turn audio, attachment and player reach on EUR WA in Azahar."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np

from compare_pcm import RATE, align, correlation, isolated_ranges, read as pcm
from compare_pickup_pose import joints
from compare_turn_pickup import read

SUPPORTS = (0x300b, 0x3012, 0x3072, 0x2aaa, 0x2d92, 0x2d87, 0x3055, 0x2ed5, 0x2dec, 0x2e8d,
            0x2c6b, 0x29f0, 0x2a73, 0x2ec0, 0x2ba0, 0x2b80, 0x2cca, 0x30a1, 0x2c3f, 0x2a2a)
HEIGHT = dict(zip(SUPPORTS, (2, 5, *range(15, 33))))
SPAN = 960
TURNS = (566, 646)


def validate(a, hands, pos, item, independent):
    if (not np.all(a[:, 0] == item) or not np.array_equal(a[:, :2], hands[:, :2])
            or not np.array_equal(a[:, [15, 4]], hands[:, 3:5])):
        raise ValueError('Trace mismatch')
    grip = slice(540, 675)
    if not np.all(pos[grip, 13]-pos[grip, 1] == HEIGHT[item]):
        raise ValueError('Wrong surface height')
    if independent and (a[grip, 8].any() or not np.all(pos[grip, :3] == pos[540, :3])):
        raise ValueError('Stationary support displaced')
    for field in (7, 9, 14):
        if not np.all(a[grip, field] == a[540, field]):
            raise ValueError('Actor or attachment changed')
    if not a[540, 7] or not a[540, 9] or a[540, 14] >= 48:
        raise ValueError('Missing actors or parent link')
    for field in (8, 9):
        counts = hands[:, field].astype(int)
        expected = list(TURNS) if field == 8+int(independent) else []
        if np.any(counts > 1) or (np.flatnonzero(np.diff(counts) > 0)+1).tolist() != expected:
            raise ValueError('Wrong sound source or start')
    phase = np.full((SPAN, 2), 2)
    for tick, clip in zip(TURNS, (164, 165)):
        phase[tick:tick+15, int(independent)] = 3
        if not np.all(a[tick+1:tick+25, 4] == clip):
            raise ValueError('Wrong turn clip')
    if (not np.array_equal(a[grip][:, [6, 13]], phase[grip])
            or a[600, 12] != 0x4000 or a[674, 12] != 0):
        raise ValueError('Wrong turn phase or heading')
    if a[716, 4] != 166 or a[845, 4] != 37:
        raise ValueError('Pickup clip')
    if a[800, 9] or not a[800, 7] or a[-1, 7]:
        raise ValueError('Pickup order')


def capture(root, run, lab):
    folder = root/f'voice2460{lab}/user/sdmc/Vapecord'
    a, hands = (np.array(read(folder/f'{prefix}{run}.bin', 5*SPAN), dtype='<u4')
                for prefix in ('Pa', 'Arms'))
    pos = np.fromfile(folder/f'Pos{run}.bin', '<f4').reshape(5*SPAN, 24)
    sound = pcm(root/f'voice{run}{lab}.pcm')
    plays = isolated_ranges(sound, 10)
    offsets = [play.start/RATE - (((int(hands[t, 2]) << 32) + int(a[t, 2])) / 268123480)
               for play, t in zip(plays, (i*SPAN+k for i in range(5) for k in TURNS))]
    if max(offsets)-min(offsets) > .05:
        raise ValueError('Recording drift')
    for i in range(5):
        part = slice(i*SPAN, (i+1)*SPAN)
        yield a[part], hands[part], pos[part], [sound[p] for p in plays[2*i:2*i+2]]


def check_idle(root):
    for pair, item in zip(('AC', 'BD', 'UY', 'VZ'), (0x300b, 0x3012, 0x29f0, 0x2a2a)):
        poses = []
        for lab, idle in zip(pair, (493, 496)):
            folder = root/f'voice2460{lab}/user/sdmc/Vapecord'
            a, arms = (np.array(read(folder/f'{prefix}2484.bin', SPAN), dtype='<u4')
                       for prefix in ('Pa', 'Arms'))
            start = idle+47
            if (not np.all(a[:, 0] == item) or not np.array_equal(a[:, :2], arms[:, :2])
                    or not np.all(a[480:idle, 4] == 26) or not np.all(a[idle:start, 4] == 12)
                    or a[start-1, 15] or a[start, 15] != 1 or a[start+2, 4] != 159
                    or a[start+60, 8] != 0x4000 or a[start+134, 8]):
                raise ValueError('Unmatched pocket close or grip input')
            poses.append(joints(arms[start:start+135]))
        error = np.abs(poses[0]-poses[1])
        if not (error[:4].max() < .00011 and error[4:].max() < .005):
            raise ValueError('Idle-aligned grip mismatch')


def compare(root):
    check_idle(root)
    for run in (2482, 2483):
        independent = run == 2483
        for column, pair in enumerate(('AC', 'BD', 'UY', 'VZ')):
            for i, (room, town) in enumerate(zip(*(capture(root, run, n) for n in pair))):
                item = SUPPORTS[4*i+column]
                validate(*room[:3], item, False)
                validate(*town[:3], item, independent)
                a, b = room[0], town[0]
                grip = slice(540, 675)
                buttons = np.full(132, 513 if independent else 1)
                buttons[25:34] |= 0x10000000
                buttons[105:114] |= 0x20000000
                if (not np.array_equal(a[540:672, 15], buttons)
                        or not np.array_equal(a[grip][:, [4, 5, 15]], b[grip][:, [4, 5, 15]])
                        or not np.array_equal(a[grip, 8], b[grip, 12 if independent else 8])):
                    raise ValueError(f'{item:04X} input, player or angle mismatch')
                x, y = (joints(side[1][grip]) for side in (room, town))
                entry = float(np.max(np.abs(x[:4]-y[:4])))
                hand = float(np.max(np.abs(x[4:]-y[4:])))
                if not (entry < 1.44 and hand < .005):
                    raise ValueError(f'{item:04X} hand error {hand}')
                for tick, ref, actual in zip(TURNS, room[3], town[3]):
                    if not independent and not np.array_equal(ref, actual):
                        raise ValueError('Loaded support PCM differs')
                    if min(len(ref), len(actual)) < 14206 or max(len(ref), len(actual)) > 14208:
                        raise ValueError('Unexpected quarter-turn duration')
                    left = ref.astype(float)
                    padded = np.pad(actual.astype(float), ((4, 4), (0, 0)))
                    start = align(left, padded)
                    right = padded[start:start+len(left)]
                    corr = min(correlation(left, right))
                    gain = (left*right).sum(axis=0)/(left*left).sum(axis=0)
                    predicted = town[2][tick, 21 if independent else 9]/room[2][tick, 9]
                    if not (abs(start-4) <= 1 and corr > .99999 and np.max(abs(gain-predicted)) < .0001):
                        raise ValueError(f'{item:04X} level mismatch {gain} vs {predicted}')
                    yield (run, pair, f'{item:04X}', HEIGHT[item], tick, f'{entry:.6f}',
                           f'{hand:.6f}', f'{predicted:.5f}',
                           len(ref), len(actual), f'{corr:.6f}', *(f'{v:.5f}' for v in gain))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    results = list(compare(parser.parse_args().root))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('run', 'pair', 'support', 'height', 'tick', 'entry_error', 'hand_error', 'predicted_gain', 'room_frames',
                     'town_frames', 'correlation', 'left_gain', 'right_gain'))
    writer.writerows(results)
