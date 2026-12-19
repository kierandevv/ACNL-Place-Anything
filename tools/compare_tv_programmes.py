"""Verify native programme state, gain and pan for all 20 EUR WA floor TVs."""
import argparse
import csv
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, read as pcm
from compare_receiver_audio import excerpt, match

ROOT = Path(__file__).resolve().parents[1]
TRIAL = 900


def verify(rows, item, programme, *, walking=False):
    if len(rows) != TRIAL:
        raise ValueError(f'{item:04X} incomplete TV trial')
    for t, r in enumerate(rows):
        if r[0] != item or r[2] != (0x7ffe if 138 <= t <= 760 else item):
            raise ValueError(f'{item:04X} Display or pickup at {t}')
        if r[5] != int(318 <= t < 686) or (270 <= t < 760 and r[6] & 255 != int(316 <= t < 686)):
            raise ValueError(f'{item:04X} switch or source timing at {t}')
    stable = rows[365:680]
    if any(r[3] != programme or r[9] & 255 != 3 for r in stable):
        raise ValueError(f'{item:04X} programme or sound state')
    if not walking:
        cues = {voice for r in stable for voice in r[7:9] if voice}
        first, last = (0x1000a4f, 0x1000a57) if programme == 10 else (0x1000a58, 0x1000a5a)
        if not cues or any(not first <= cue <= last for cue in cues):
            raise ValueError(f'{item:04X} unexpected cues {cues}')
    levels = np.array([r[11:15] for r in stable], dtype='<u4').view('<f4')
    if not np.isfinite(levels).all():
        raise ValueError(f'{item:04X} non-finite source')
    return levels


def programme_audio(directory, pair, run, index):
    room, town = [pcm(directory/f'a{run}{p}.pcm') for p in pair]
    control = pcm(directory/f'a{(run+1 if run%2 else run-1)}{pair[1]}.pcm')
    comparisons = []
    for second in range(9):
        start = 106+30.1*index+second
        sample = excerpt(room, round(start*RATE), RATE)
        comparisons.append([match(sample, other, start-28.8, .65)[0] for other in (town, control)])
    return np.median(comparisons, axis=0)


def walking_pair(rows, item, programme):
    levels = verify(rows, item, programme, walking=True)
    positions = np.array([r[7:9] for r in rows[365:680]], dtype='<u4').view('<f4')
    if not np.isfinite(positions).all():
        raise ValueError(f'{item:04X} non-finite position')
    return np.column_stack((positions, levels))


def turns(profiles, items, run):
    logs = [read(folder/f'Pa{run}.bin', 10*TRIAL) for folder in profiles]
    peak = np.zeros(6)
    transient = np.zeros(6)
    for j, item in enumerate(items):
        i, col = divmod(j, 2)
        trials = [logs[k][i*TRIAL:(i+1)*TRIAL] for k in (col, col+2)]
        room, town = [walking_pair(trial, item, 7) for trial in trials]
        if any(a[4] != b[4] for a, b in zip(trials[0][365:680], trials[1][365:680])):
            raise ValueError(f'{item:04X} player clip mismatch')
        town[:, :2] -= (1056 if run == 1779 else 1024, 608)
        times = np.arange(365, 680)
        reset = (times >= 646) & (times <= 652)
        if run == 1779:
            reset |= (times >= 381) & (times <= 386)
        for route in (room, town):
            pivots = np.array([402, 429, 460] if run == 1779 else [405, 435, 464]) - 365
            east, west, end = route[pivots]
            if not (east[0] > west[0]+60 and end[0] > west[0]+60 and
                    east[4] < 0 < west[4] and end[4] < 0):
                raise ValueError(f'{item:04X} missing turn or stereo reversal')
        delta = np.abs(room-town)
        if (delta[:, :2] > .001).any() or (delta[:, 2] > 0).any():
            raise ValueError(f'{item:04X} position or source volume mismatch')
        if (delta[~reset] > .001).any():
            raise ValueError(f'{item:04X} movement or sound mismatch')
        peak = np.maximum(peak, delta[~reset].max(axis=0))
        transient = np.maximum(transient, delta[reset].max(axis=0))
    print(f'R{run} {len(items)} pairs, max X/Z and source errors {peak}, '
          f'scripted reset errors {transient}')


def walking(profiles, items, depth):
    # Sample from first displacement through the idle hold, before each
    # scripted reset. Measure the two reset transients separately.
    moving = np.r_[387:500, 507:645] - 365
    reset = np.r_[380:387, 500:507] - 365
    runs = [(1380, 7)] if depth else [(1378, 7), (1381, 9)]
    for run, programme in runs:
        logs = [read(folder/f'Pa{run}.bin', 10*TRIAL) for folder in profiles]
        peak = np.zeros(6)
        transient = np.zeros(4)
        for j, item in enumerate(items):
            i, col = divmod(j, 2)
            room, town = [walking_pair(logs[k][i*TRIAL:(i+1)*TRIAL], item, programme)
                          for k in (col, col+2)]
            town[:, :2] -= (1056, 608)
            if depth:
                if (room[387-365, 1] >= 336 or room[507-365, 1] <= 288
                        or room[450-365, 1] > 290 or room[600-365, 1] < 330
                        or room[450-365, 5] <= room[600-365, 5]):
                    raise ValueError(f'R{run} {item:04X} missing depth change')
            elif (room[387-365, 0] <= 256 or room[507-365, 0] >= 256
                    or room[450-365, 0] < 300 or room[600-365, 0] > 212
                    or room[450-365, 4] >= 0 or room[600-365, 4] <= 0):
                raise ValueError(f'R{run} {item:04X} missing walk or stereo reversal')
            if not np.allclose(room[moving], town[moving], atol=.001, rtol=0):
                raise ValueError(f'R{run} {item:04X} walking position or source mismatch')
            delta = np.abs(room - town)
            peak = np.maximum(peak, delta[moving].max(axis=0))
            transient = np.maximum(transient, delta[reset, 2:].max(axis=0))
        print(f'R{run} {len(items)} pairs, max X/Z and source errors {peak}, '
              f'scripted reset source errors {transient}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D trace directories')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--walk', action='store_true', help='R1378 and R1381 U V Y Z horizontal walks')
    mode.add_argument('--depth', action='store_true', help='R1380 A B C D depth walks')
    mode.add_argument('--turns', action='store_true', help='A B C D uninterrupted reversals')
    parser.add_argument('--audio', type=Path, help='PCM captures for R1289–90 and R1309–10')
    args = parser.parse_args()
    with (ROOT/'docs/receivers.csv').open() as source:
        items = [int(row['item'], 16) for row in csv.DictReader(source) if row['kind'] == '41']
    if len(items) != 20:
        raise ValueError('Expected 20 TV models')
    if args.walk or args.depth or args.turns:
        if args.audio:
            parser.error('--audio requires stationary traces')
        if args.turns:
            for run in (1779, 1783):
                turns(args.profiles, items, run)
            return
        return walking(args.profiles, items, args.depth)
    for run, programme in ((1299, 10), (1300, 11), (1302, 10), (1303, 11), (1305, 10), (1306, 11),
                           (1309, 11), (1310, 10)):
        logs = [read(folder/f'Pa{run}.bin', 10*TRIAL) for folder in args.profiles]
        levels = []
        for j, item in enumerate(items):
            i, col = divmod(j, 2)
            # The historical town C sequence lost control on the sixth
            # model. Keep the incomplete comparison out of the denominator.
            if run == 1303 and col == 0 and i >= 5:
                continue
            room, town = [verify(logs[k][i*TRIAL:(i+1)*TRIAL], item, programme)
                          for k in (col, col+2)]
            if run >= 1305:
                if not np.allclose(room, town, atol=.001, rtol=0):
                    raise ValueError(f'R{run} {item:04X} gain, pan or distance mismatch')
            elif run >= 1302:
                if not np.allclose(room[:250], town[:250], atol=.001, rtol=0) or town[-1, 1] >= .73:
                    raise ValueError(f'R{run} expected idle-camera fade')
            elif not .80 < town[135, 1] < .81:
                raise ValueError(f'R{run} pre-fix gain did not reproduce')
            levels.append(town[135, 1])
            if args.audio and (run < 1302 or run >= 1309):
                capture = run if run >= 1309 else 1290 if programme == 10 else 1289
                scores = programme_audio(args.audio, ('AC', 'BD')[col], capture, i)
                print(f'{item:04X} programme {programme}, mixed/control {scores.round(4)}')
        print(f'R{run} {len(levels)} pairs, distance gain {min(levels):.5f}–{max(levels):.5f}')


if __name__ == '__main__':
    main()
