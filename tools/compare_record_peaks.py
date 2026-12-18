"""Compare alternating phonograph starts and stops in disposable EUR WA labs."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, read as pcm
from compare_receiver_audio import excerpt, match


def check(rows, sustained):
    for i in range(10):
        start = 400+200*i
        load = 16 if i == 0 else 22
        for t in range(200):
            r = rows[start+t]
            state = 0 if t < load or t >= 136 else 1 if t < load+16 else 7 if t < 130 else 8
            song = (3 if i%2 else 0) if load <= t < 130 else 0xffffffff
            mechanical = load+17 <= t < 137
            quiet = (sustained and start+t >= 433) or load+17 <= t < 131
            if (r[0] != 0x2c46 or r[2] != 0x7ffe or r[4:6] != (song, state)
                    or r[15] != (0x1000867 if mechanical else 0)
                    or r[9] != (0x3e400000 if quiet else 0x3f800000)):
                raise ValueError(f'Song, stop or gain changed at {start+t}')
    if (rows[2440][5] != 7 or rows[2670][2] != 0x7ffe or rows[2671][2] != 0x2c46
            or rows[2700][5] or rows[2700][9] != 0x3f800000):
        raise ValueError('Final restart or pickup failed')


def full_scale(audio):
    for index, values in enumerate(audio.T):
        rail = np.flatnonzero((values == 32767) | (values == -32768))
        if len(rail):
            for group in np.split(rail, np.flatnonzero(np.diff(rail)>1)+1):
                yield index, group[0]/RATE, len(group)


def intros(reference, town, start, period, gap, radius):
    # Match each intro separately. Wall time between starts differs
    # substantially across captures even for identical game inputs.
    positions = []
    scores = []
    for index in range(11):
        track = index % 2
        anchor = (107.161, 114.275)[track]
        sample = excerpt(reference, round(anchor*RATE), RATE)
        score, second = match(sample, town, start+period*(index//2)+gap*track, radius)
        positions.append(second)
        scores.append(score)
    if min(scores) < .75 or any(b <= a for a, b in zip(positions, positions[1:])):
        raise ValueError('Unconfirmed song or non-monotonic intro')
    return positions, min(scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('folders', nargs=4, type=Path, help='A B C D trace directories')
    args = parser.parse_args()
    room = pcm(args.audio/'a699B.pcm')
    for n in 'AC':
        town = pcm(args.audio/f'a699{n}.pcm')
        starts, score = intros(room, town, 80, 19.65, 10, 4)
        for channel, second, count in full_scale(town):
            following = next(s for s in starts if s > second)
            print(f'R699 {n} channel {channel} {count} samples at {second:.5f}, '
                  f'{following-second:.3f}s before next anchor')
    for n, folder in zip('ABCD', args.folders):
        check(read(folder/'Pa1350.bin', 3160), n in 'BD')
        town = pcm(args.audio/f'a1350{n}.pcm')
        starts, score = intros(room, town, 78.5, 13.78, 7, 2)
        if len(town) < (starts[-1]+8)*RATE or list(full_scale(town)):
            raise ValueError('Incomplete recording or full-scale sample')
        peak = abs(town[78*RATE:148*RATE].astype(np.int32)).max(axis=0)
        print(f'R1350 {n} minimum correlation {score:.4f}, 78–148s peaks {peak}')


if __name__ == '__main__':
    main()
