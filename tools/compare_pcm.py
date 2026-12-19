"""Identify two songs in paired Azahar PCM captures. Requires NumPy."""
import argparse
from pathlib import Path

import numpy as np

RATE = 32728


def isolated_ranges(sound, count, *, gap=.3):
    """Find solo cues after the private volume filter takes effect at boot."""
    active = np.flatnonzero(sound.any(axis=1))
    bursts = np.split(active, np.flatnonzero(np.diff(active) > gap * RATE) + 1)
    plays = [b for b in bursts if len(b) and b[0] > 15 * RATE]
    if len(plays) != count or len(sound) - plays[-1][-1] < RATE:
        raise ValueError(f'Expected {count} complete playback windows')
    return [slice(int(b[0]), int(b[-1])+1) for b in plays]


def read(path):
    if path.stat().st_size % 4:
        raise ValueError(f'truncated stereo sample in {path}')
    return np.memmap(path, dtype='<i2', mode='r').reshape(-1, 2)


def correlation(x, y):
    x = x - x.mean(axis=0)
    y = y - y.mean(axis=0)
    energy = np.sqrt((x*x).sum(axis=0) * (y*y).sum(axis=0))
    if np.any(energy == 0):
        raise ValueError('silent channel')
    return (x*y).sum(axis=0) / energy


def align(x, y):
    """Find one sample offset using just the initial mono excerpt."""
    x = x.mean(axis=1)
    y = y.mean(axis=1)
    x -= x.mean()
    n = len(x)
    if len(y) < n or not x.any():
        raise ValueError('short reference or silent excerpt')
    size = 1 << (len(y)-1).bit_length()
    product = np.fft.rfft(y, size) * np.fft.rfft(x, size).conj()
    valid = np.fft.irfft(product, size)[:len(y)-n+1]
    sums = np.r_[0, y.cumsum()]
    squares = np.r_[0, (y*y).cumsum()]
    energy = squares[n:] - squares[:-n] - (sums[n:]-sums[:-n])**2/n
    scores = np.full_like(valid, -np.inf)
    np.divide(valid, np.sqrt(energy.clip(min=0)), out=scores, where=energy > 0)
    if not np.isfinite(scores).any():
        raise ValueError('silent reference')
    return int(scores.argmax())


def measure(town, house, start, rate=RATE):
    # Use a single offset for both channels and every subsequent window.
    i = start * rate
    j = i + 8 * rate
    end = j + 24 * rate
    if i < 0 or len(town) < end or len(house) < end:
        raise ValueError('missing playback window')
    lag = align(town[i:j], house[i:min(j+60*rate, len(house)-(end-j))])
    scores = [correlation(town[k:k+2*rate], house[k+lag:k+lag+2*rate])
              for k in range(j, end, 2*rate)]
    return lag, np.median(scores, axis=0)


def verify(towns, houses, start, rate=RATE):
    for i, town in enumerate(towns):
        lag, match = measure(town, houses[i], start, rate)
        _, control = measure(town, houses[1-i], start, rate)
        print(f'pair {i+1}, lag {lag}, median L/R {match.round(4)}, '
              f'other song {control.round(4)}')
        if np.any(match < 0.5) or np.any(match-control < 0.4):
            raise ValueError('song identity inconclusive')


def variants(town, house, other, start):
    for k in range(12):
        # Short cycles use two seconds for alignment and three for identification.
        i = round((start + k*22.75)*RATE)
        j = i + 2*RATE
        end = j + 3*RATE
        scores = []
        for room in [house, other]:
            left = i + 24*RATE
            if i < 0 or end > len(town) or end+34*RATE > len(room):
                raise ValueError('missing cycle')
            lag = align(town[i:j], room[left:j+34*RATE]) + left-i
            scores.append(correlation(town[j:end], room[j+lag:end+lag]))
        match, control = scores
        print(f'cycle {k+1}, L/R {match.round(4)}, other song {control.round(4)}')
        if np.any(match-control < 0.2):
            raise ValueError('short excerpt inconclusive')


def tail_difference(first, second, start, rate=RATE):
    """Align on an active song, then isolate a difference bracketed by identical PCM."""
    i = int(start * rate)
    if i < rate or i + 5 * rate > min(len(first), len(second)):
        raise ValueError('Incomplete stop window')
    shift = align(first[i:i+rate], second[i:i+2*rate])
    a = first[i-rate:i+4*rate].astype(np.int32)
    b = second[i-rate+shift:i+4*rate+shift].astype(np.int32)
    delta = b - a
    edges = np.flatnonzero(delta.any(axis=1))
    if not len(edges) or edges[0] < 2*rate or edges[-1] >= 3*rate:
        raise ValueError('No isolated tail or unrelated background differences')
    return shift, delta[edges[0]:edges[-1]+1]


def record_tails(first, second):
    # R699 indoor B/D. These ten anchors locate the two alternating
    # song intros in B. The detached sound is panned fully left.
    starts = (107.161, 114.275, 120.732, 127.651, 134.103, 141.022,
              147.473, 154.392, 160.849, 167.763)
    windows = []
    for start in starts:
        try:
            shift, delta = tail_difference(first, second, start)
        except ValueError as error:
            print(f'{start}: excluded ({error})')
            continue
        if delta[:, 1].any() or len(delta) > RATE // 4:
            print(f'{start}: excluded (right channel changed or long difference)')
            continue
        windows.append((shift, delta))
    if len(windows) < 3:
        raise ValueError('Fewer than three isolated stop differences')
    shift, difference = windows[0]
    if any(offset != shift or not np.array_equal(difference, other)
           for offset, other in windows[1:]):
        raise ValueError('Stop differences were not repeatable')
    rms = np.sqrt(np.mean(difference[:, 0].astype(float)**2))
    print(f'{len(windows)} isolated stops, offset {shift}, {len(difference)} frames, peak {abs(difference).max()}, '
          f'left RMS {20*np.log10(rms / 32768):.2f} dBFS, right unchanged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs=4, help='town1 house1 town2 house2, s16le stereo')
    parser.add_argument('--start', type=int, help='town excerpt start in seconds')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--tails', action='store_true', help='R699 repeated stops in indoor B/D')
    group.add_argument('--variants', action='store_true', help='12 short cycles per pair')
    args = parser.parse_args()
    a, b, c, d = map(read, args.files)
    for path, samples in zip(args.files, (a, b, c, d)):
        peaks = np.count_nonzero((samples == -32768) | (samples == 32767))
        print(f'{path.name}: {peaks} full-scale channel samples')
    if args.tails:
        record_tails(b, d)
    elif args.variants:
        for x, y, other in ((a, b, d), (c, d, b)):
            variants(x, y, other, 74 if args.start is None else args.start)
    else:
        verify([a, c], [b, d], 88 if args.start is None else args.start)
