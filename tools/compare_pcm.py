"""Identify two songs in paired Azahar PCM captures. Requires NumPy."""
import argparse
from pathlib import Path

import numpy as np

RATE = 32728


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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs=4, help='town1 house1 town2 house2, s16le stereo')
    parser.add_argument('--start', type=int, help='town excerpt start in seconds')
    parser.add_argument('--variants', action='store_true', help='12 short cycles per pair')
    args = parser.parse_args()
    a, b, c, d = map(read, args.files)
    for path, samples in zip(args.files, (a, b, c, d)):
        peaks = np.count_nonzero((samples == -32768) | (samples == 32767))
        print(f'{path.name}: {peaks} full-scale channel samples')
    if args.variants:
        for x, y, other in ((a, b, d), (c, d, b)):
            variants(x, y, other, 74 if args.start is None else args.start)
    else:
        verify([a, c], [b, d], 88 if args.start is None else args.start)
