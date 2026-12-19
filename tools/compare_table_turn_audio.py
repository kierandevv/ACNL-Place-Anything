"""Check table-only and independent quarter turns on private EUR WA recordings."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np

from compare_pcm import RATE, correlation, isolated_ranges, read as pcm
from compare_pickup_pose import joints
from compare_receiver_audio import match
from compare_turn_pickup import read

STARTS = (731, 951)


def capture(root, run, lab):
    folder = root/f'voice2460{lab}/user/sdmc/Vapecord'
    main, arms = (np.array(read(folder/f'{name}{run}.bin', 1600), dtype='<u4')
                  for name in ('Pa', 'Arms'))
    independent = lab in 'CY'
    tv = 0x2d31 if lab in 'ABCD' else 0x2f28
    if (not np.all(main[260:, 0] == tv) or not np.array_equal(main[:, :2], arms[:, :2])
            or not np.array_equal(main[:, [15, 4]], arms[:, 3:5])):
        raise ValueError(f'{run}{lab} trace mismatch')
    active = main[705:1170]
    for col in (7, 9):
        if not active[0, col] or np.any(active[:, col] != active[0, col]):
            raise ValueError('Actor lost during grip')
    if (np.any(active[:, 14] != active[0, 14]) or active[0, 14] >= 48 or
            main[1350, 9] or not main[1350, 7] or main[-1, 7]):
        raise ValueError('Attachment or pickup order')
    for col in (8, 9):
        expected = list(STARTS) if col == 8+int(independent) else []
        counts = arms[:, col].astype(int)
        if np.any(counts > 1) or (np.flatnonzero(np.diff(counts) > 0)+1).tolist() != expected:
            raise ValueError('Incorrect rotation sound source or timing')
    for start, clip, stick in zip(STARTS, (165, 164), (0x20000000, 0x10000000)):
        hold = 513 if lab in 'ACUY' else 1
        if (not np.all(main[start-1:start+8, 15] == (stick | hold))
                or not np.all(main[start+1:start+25, 4] == clip)):
            raise ValueError('Incorrect player turn')
    phase = np.full((465, 2), 2)
    for start in STARTS:
        phase[start-705:start-690, int(independent)] = 3
    if (not np.array_equal(active[:, [6, 13]], phase)
            or (independent and active[:, 8].any())
            or active[195, 12] != 0xc000 or active[-1, 12] != 0):
        raise ValueError('Incorrect rotating actor or angle')
    return main, joints(arms)


def compare_pose(room, town, independent):
    a, x = room
    b, y = town
    if (not np.array_equal(a[705:1170, [4, 5, 15]], b[705:1170, [4, 5, 15]])
            or not np.array_equal(a[705:1170, 8], b[705:1170, 12 if independent else 8])):
        raise ValueError('Player pose or moving actor mismatch')
    for start in STARTS:
        window = slice(start+1, start+49)
        error = float(np.abs(x[window]-y[window]).max())
        if not error < .1:
            raise ValueError(f'Hand displacement {error}')
        yield error

def spatial(root, run, lab):
    path = root/f'voice2460{lab}/user/sdmc/Vapecord/Pos{run}.bin'
    return np.fromfile(path, '<f4').reshape(1600, 24)


def clips(root, run, lab):
    sound = pcm(root/f'voice{run}{lab}.pcm')
    windows = isolated_ranges(sound, 2)
    if not 7.3 < (windows[1].start-windows[0].start)/RATE < 7.5:
        raise ValueError('Wrong turn spacing')
    return [(sound[w], w.start/RATE) for w in windows]


def levels(reference, actual, independent):
    if not independent and not np.array_equal(reference, actual):
        raise ValueError('Loaded support waveform differs')
    if len(reference) != 14207 or len(actual) != (14206 if independent else 14207):
        raise ValueError('Unexpected cue length')
    a, b = reference[:len(actual)].astype(float), actual.astype(float)
    corr = float(min(correlation(a, b)))
    gains = (a*b).sum(axis=0)/(a*a).sum(axis=0)
    if not (corr > .9999 and np.all((gains > .95) & (gains <= 1.001))
            and abs(gains[0]-gains[1]) < .001):
        raise ValueError('Unexpected rotation audio level or pan')
    return corr, float(gains.mean())


def compare(root):
    for pair in ('AC', 'BD', 'UY', 'VZ'):
        inside, outside = pair
        independent = outside in 'CY'
        room, town = (capture(root, 2480, lab) for lab in pair)
        errors = list(compare_pose(room, town, independent))
        # The tool button rotates the camera only indoors. Confirm the
        # listener discrepancy separately from the neutral-camera match.
        for run in (2477, 2479, 2478):
            a = capture(root, 2477 if run == 2478 else run, inside)
            b = capture(root, run, outside)
            list(compare_pose(a, b, independent))
        r, s = (spatial(root, 2479, lab) for lab in pair)
        if not (abs(r[549, 5]-16) < .001 and abs(r[731, 5]-37.3553) < .001
                and abs(s[731, 5]-16) < .001):
            raise ValueError('Camera control changed')
        r, s = (spatial(root, 2480, lab) for lab in pair)
        if not np.array_equal(r[705:1170, [5, 6, 9, 11]], s[705:1170, [5, 6, 9, 11]]):
            raise ValueError('Support projection differs')
        if independent and not np.all(s[705:1170, :3] == s[705, :3]):
            raise ValueError('Support moved during independent turn')
        mixed = pcm(root/f'voice2478{outside}.pcm')
        house, village = [clips(root, 2480, lab) for lab in pair]
        for j, tick in enumerate(STARTS):
            ref = house[j][0]
            actual, onset = village[j]
            corr, gain = levels(ref, actual, independent)
            score, at = match(ref, mixed, onset, 1, 1)
            control, _ = match(ref, mixed, at-4, .4, 1)
            if score < .2 or score-control < .15:
                raise ValueError('Inconclusive mixed turn sound')
            yield (pair, f'{room[0][tick, 0]:04X}', 'TV' if independent else 'table',
                   tick, f'{errors[j]:.6f}', len(actual), f'{corr:.7f}', f'{gain:.5f}',
                   f'{score:.4f}', f'{control:.4f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    results = list(compare(parser.parse_args().root))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('pair', 'item', 'turning', 'tick', 'hand_error', 'frames',
                     'correlation', 'relative_gain', 'mixed_score', 'control'))
    writer.writerows(results)
