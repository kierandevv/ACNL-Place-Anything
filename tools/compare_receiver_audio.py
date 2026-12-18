"""Compare private EUR WA clock and TV captures. Requires NumPy."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import align, correlation, read as pcm, RATE


def excerpt(audio, start, size):
    result = audio[start:start+size]
    if start < 0 or len(result) != size:
        raise ValueError('Incomplete audio window')
    return result


def match(reference, audio, centre, radius, difference=0):
    start = round((centre-radius)*RATE)
    window = excerpt(audio, start, len(reference)+round(2*radius*RATE))
    x, y = (np.diff(block.astype(float), n=difference, axis=0) for block in (reference, window))
    offset = align(x, y)
    score = correlation(x, y[offset:offset+len(x)])
    return float(min(score)), (start+offset)/RATE


def clock(rows, item, cue):
    starts = [t for t in range(530, 1640) if rows[t][6] == cue and rows[t-1][6] != cue]
    if (len(starts) < 35 or any(not 28 <= b-a <= 32 for a, b in zip(starts, starts[1:]))
            or any(r[0] != item or r[2] != 0x7ffe or r[13] != 2 for r in rows[530:1640])
            or rows[1641][2] != item):
        raise ValueError(f'{item:04X} incorrect tick cadence or placement')


def ticks(room, town, other, stamp, centre):
    # Take a single tick from the house. Let each independent recording
    # vary slightly in update rate without searching an entire second.
    reference = excerpt(room, round(stamp*RATE)-320, 1800)
    scores = []
    for audio in (town, other):
        results = [match(reference, audio, centre+t, .15, 2) for t in range(26)]
        scores.append([s for s, _ in results])
    good, control = np.median(scores, axis=1)
    if good < .45 or good-control < .3 or sum(s > .6 for s in scores[0]) < 10:
        raise ValueError('Inconclusive clock tick identification')
    return good, control


def receiver(rows, item):
    for t in range(630, 1640):
        r = rows[t]
        if r[0] != item or r[2] != 0x7ffe or r[8] != int(646 <= t < 1366):
            raise ValueError(f'{item:04X} unexpected TV state at {t}')
    if rows[646][6] != 0x100095e or rows[1366][6] != 0x100095f or rows[1641][2] != item:
        raise ValueError('Missing switch cue or failed pickup')


def television(room, town, other):
    # Align on the first excerpt and allow a small drift on held-out
    # programme windows. Give the clock-only control a wider search.
    _, origin = match(excerpt(room, 117*RATE, 2*RATE), town, 88, 1)
    scores = []
    for t in range(119, 135):
        ref = excerpt(room, t*RATE, RATE)
        good, _ = match(ref, town, origin+t-117, .015)
        control, _ = match(ref, other, origin+t-117, .25)
        scores.append((good, control))
    good, control = np.median(scores, axis=0)
    if good < .09 or good-control < .05 or sum(a > .2 and a-b > .15 for a, b in scores) < 2:
        raise ValueError('TV programme identification inconclusive')
    return good, control


def strikes(rows, item, cue, gap):
    if (rows[680][3] != 11 or rows[681][3] != 12 or rows[681][8] != 12
            or rows[1250][8] != 255 or rows[1641][2] != item
            or any(r[0] != item or r[2] != 0x7ffe or r[13] != 2 for r in rows[680:1251])):
        raise ValueError(f'{item:04X} missing simulated hour change')
    starts = [(t, rows[t][j]) for t in range(680, 1250) for j in (6, 11)
              if rows[t][j] in (0x1000863, 0x1000864) and rows[t-1][j] != rows[t][j]]
    expected = [(682+i*gap, cue) for i in range(12)] if cue else []
    if starts != expected:
        raise ValueError(f'{item:04X} wrong chime count or spacing')


def chimes(room, town, other):
    scores = []
    for t in range(115, 127):
        ref = excerpt(room, t*RATE, RATE)
        scores.append([match(ref, clip, t-28.8, .12)[0] for clip in (town, other)])
    good, control = np.median(scores, axis=0)
    if good < .2 or good-control < .15:
        raise ValueError('Chime identification inconclusive')
    return good, control


def hands(rows, item, pickup):
    if rows[pickup+1][2] != item:
        raise ValueError(f'{item:04X} pickup missing')
    matrices = np.array(rows, dtype=np.uint32).view(np.float32)[:, 8:]
    samples = {}
    peak = 0.
    for t in range(600, pickup, 4):
        for i in (0, 1):
            r, base = rows[t+i], rows[t+i+2]
            h, m = r[3:5]
            if (r[0] != item or r[2] != 0x7ffe or h >= 24 or m >= 60 or r[6] != 1
                    or r[7] >= 64 or r[7] != base[7] or r[7] == rows[t+1-i][7]):
                raise ValueError(f'{item:04X} invalid hand {i} at {t}')
            live, rest = matrices[t+i], matrices[t+i+2]
            if (not np.isfinite([live, rest]).all()
                    or min(np.hypot(row[0], row[1]) for row in (live, rest)) < .001):
                raise ValueError('Missing clock joint transform')
            # Rotate in the clock face's own plane. The second row is
            # foreshortened on tilted clocks, including 2A97.
            angle = np.arctan2(rest[1], rest[0])-np.arctan2(live[1], live[0])
            expected = 6*m if i else 30*(h % 12)+.5*m
            error = abs((float(np.degrees(angle))+expected+180) % 360-180)
            if error > .01:
                raise ValueError(f'{item:04X} hand {i} error {error:.4f} at {t}')
            peak = max(peak, error)
            samples[h, m, i] = live
    return samples, peak


def faces(profiles):
    import csv
    with (Path(__file__).resolve().parents[1]/'docs'/'receivers.csv').open() as f:
        clocks = [int(r['item'], 16) for r in csv.DictReader(f) if r['kind'] in ('57', '58', '59')]
    if len(set(clocks)) != 28 or len(clocks) != 28:
        raise ValueError('Unexpected clock list')
    clocks[2], clocks[3] = clocks[3], clocks[2]
    peak, common = 0., 0
    for run, start, count in ((1029, 0, 1), (1030, 2, 1), (1031, 4, 6), (1032, 16, 6)):
        size, pickup = (2920, 2780) if count == 1 else (920, 800)
        for offset, pair in enumerate(('BD', 'AC')):
            traces = [read(profiles[key]/f'Pa{run}.bin', size*count) for key in pair]
            for j in range(count):
                item = clocks[start+2*j+offset]
                (room, x), (town, y) = [hands(rows[j*size:(j+1)*size], item, pickup) for rows in traces]
                peak = max(peak, x, y)
                shared = room.keys() & town.keys()
                for key in shared:
                    if not np.allclose(room[key], town[key], rtol=0, atol=.0001):
                        raise ValueError(f'{item:04X} joint mismatch at {key}')
                common += bool(shared)
    print(f'Clock hand peak error {peak:.5f} degrees, {common} models sampled at the same minute')


def hour_change(rows, item, cue):
    transitions = [t for t in range(600, 6400) if rows[t][3] != rows[t-1][3]]
    if len(transitions) != 1:
        raise ValueError('Expected one natural hour change')
    t = transitions[0]
    before, after = rows[t-1], rows[t]
    if (before[3] != 12 or before[12:15:2] != (59, 59)
            or after[3] != 13 or after[12:15:2] != (0, 0) or after[8] != 1
            or rows[6481][2] != item):
        raise ValueError('Missing natural rollover or pickup')
    starts = [(i, r[j]) for i, r in enumerate(rows) for j in (6, 11)
              if r[j] in (0x1000863, 0x1000864) and rows[i-1][j] != r[j]]
    if starts != [(t+1, cue)]:
        raise ValueError('Incorrect one o’clock chime')


def compass(room, town, item, sign, table=0):
    first = 1080 if table else 900
    joint = 1 if item == 0x2c11 else 3
    if any(r[-1][2] != item for r in (room, town)):
        raise ValueError('Compass pickup failed')
    for t in range(first-100, 2780):
        a, b = room[t], town[t]
        if a[0] != item or a[2] != 0x7ffe or a[6] != joint or a != b:
            raise ValueError(f'{item:04X} turn or needle mismatch at {t}')
    transforms = np.array(room, dtype=np.uint32).view(np.float32)[:, 7:]
    for i in range(4):
        begin = first+400*i
        rest = begin+180
        turns = min(i+1, 2 if sign == 1 else 0) if table == 0x29e4 else i+1
        yaw = sign*turns*16384 % 65536
        if room[rest][3] != yaw:
            raise ValueError('Compass did not complete the turn')
        matrix = transforms[rest].reshape(3, 3)
        target = -yaw*np.pi/32768
        if not np.allclose(matrix[0], (np.cos(target), 0, np.sin(target)), atol=.0001):
            raise ValueError('Compass needle failed to settle')


def simultaneous(rows, item, start):
    if (rows[483][2] != 0x7ffe or rows[690][2] != 0x2f28 or rows[843][2] != 0x7ffe
            or rows[2701][2] != item or rows[start][12] != 0x100095e
            or rows[2076][12] != 0x100095f):
        raise ValueError('Missing clock, TV, switch cue or pickup')
    ticks = []
    for t in range(1000, 2660):
        r = rows[t]
        if r[0] != item or r[2] != 0x7ffe or r[11] != int(start <= t < 2076) or r[15] != 2:
            raise ValueError(f'Unexpected simultaneous receiver state at {t}')
        if 0x1000860 in r[7:9] and 0x1000860 not in rows[t-1][7:9]:
            ticks.append(t)
    if (len(ticks) < 54 or any(not 28 <= b-a <= 32 for a, b in zip(ticks, ticks[1:]))
            or sum(start <= t < 2076 for t in ticks) < 23):
        raise ValueError('Tick interrupted by TV playback')


def mixed_ticks(template, audio, centre):
    scores = [[match(template, audio, centre+i+d, .12, 2)[0] for d in (0, .5)] for i in range(18)]
    good, control = np.median(scores, axis=0)
    if good-control < .15 or max(a for a, _ in scores) < .6:
        raise ValueError('Mixed clock tick inconclusive')
    return good, control


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path, help='Folder containing the private stereo PCM captures')
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    args = parser.parse_args()
    profiles = dict(zip('ABCD', args.profiles))

    faces(profiles)
    for run, table in ((1034, 0), (1035, 0), (1039, 0x29f0), (1040, 0x29e4)):
        for pair in ('AC', 'BD'):
            room, town = (read(profiles[k]/f'Pa{run}.bin', 2920) for k in pair)
            item = 0x2c11 if table or pair == 'AC' else 0x2b4d
            positive = pair == 'AC' if table else run == 1034
            compass(room, town, item, 1 if positive else -1, table)
    print('Compass joints and player clips matched on floor and tables')
    for key, folder in profiles.items():
        item, cue = (0x2a35, 0x1000864) if key in 'AC' else (0x29fe, 0x1000863)
        hour_change(read(folder/'Pa1033.bin', 6640), item, cue)

    def audio(run, key):
        return pcm(args.audio/f'a{run}{key}.pcm')

    template = excerpt(audio(1025, 'A'), round(112.4372*RATE)-320, 1800)
    for key, t in zip('ABCD', (139, 139.25, 110.52, 110.05)):
        clock_id, start = (0x2c51, 1046) if key in 'AC' else (0x2c58, 1336)
        simultaneous(read(profiles[key]/'Pa1042.bin', 2900), clock_id, start)
        good, control = mixed_ticks(template, audio(1042, key), t)
        print(f'{key} clock with TV {good:.3f}, control {control:.3f}')

    for key, t in zip('ABCD', (139.1, 139.95, 110.49, 110.06)):
        clock_id, start = (0x2c51, 1046) if key in 'AC' else (0x2c58, 1336)
        simultaneous(read(profiles[key]/'Pa1043.bin', 2900), clock_id, start)
        mixed_ticks(template, audio(1043, key), t)

    # The two clocks tick out of phase between profiles. Score longer
    # common programme windows separately from the tick template.
    for a, b, delta in (('A', 'C', -28.71), ('B', 'D', -28.815)):
        room = audio(1043, a)
        scores = []
        for run in (1043, 1025, 1042):
            town = audio(run, b)
            scores.append(np.median([match(excerpt(room, t*RATE, RATE), town, t+delta, .03)[0]
                                     for t in range(139, 157)]))
        print(f'{a}/{b} mixed TV and controls {np.round(scores, 3)}')
        if scores[0] < 2*max(scores[1:]) or scores[0] < .04:
            raise ValueError('Mixed programme identification inconclusive')

    for a, b, other, item, cue, tv, stamp, centre in (
        ('A', 'C', 'D', 0x2a07, 0x1000860, 0x2a6c, 112.4372, 83.7743),
        ('B', 'D', 'C', 0x29fe, 0x1000862, 0x2f28, 112.918, 86.279),
    ):
        for key in (a, b):
            clock(read(profiles[key]/'Pa1025.bin', 1800), item, cue)
            receiver(read(profiles[key]/'Pa1026.bin', 1800), tv)
        good, control = ticks(audio(1025, a), audio(1025, b), audio(1025, other), stamp, centre)
        print(f'Clock {item:04X} median {good:.3f}, control {control:.3f}')
        good, control = television(audio(1026, a), audio(1026, b), audio(1025, b))
        print(f'TV {tv:04X} median {good:.3f}, control {control:.3f}')

    for run, a, b, other, item, cue, gap in (
        (1027, 'A', 'C', 'D', 0x2a07, 0, 0),
        (1027, 'B', 'D', 'C', 0x29fe, 0x1000863, 45),
        (1028, 'A', 'C', 'D', 0x2a13, 0x1000863, 45),
        (1028, 'B', 'D', 'C', 0x2a35, 0x1000864, 35),
    ):
        house, town = (read(profiles[k]/f'Pa{run}.bin', 1800) for k in (a, b))
        for rows in (house, town):
            strikes(rows, item, cue, gap)
        if any(x[8:11] != y[8:11] for x, y in zip(house[680:1251], town[680:1251])):
            raise ValueError('Different strike countdowns')
        if cue:
            good, control = chimes(audio(run, a), audio(run, b), audio(run, other))
            print(f'Chime {item:04X} median {good:.3f}, control {control:.3f}')


if __name__ == '__main__':
    main()
