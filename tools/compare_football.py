"""Identify football samples in private EUR Welcome amiibo Azahar mixes."""
import argparse
import csv
import struct
from pathlib import Path

import numpy as np

from compare_pcm import RATE, read
from compare_receiver_audio import excerpt
from compare_tv_programmes import ROOT, TRIAL, verify, read as trace
from sound import verify as verify_archive


def wave(data, index, *, archive=0x1064c40):
    # Default to group 28, bank 0x220, CWAR 0x8dc in the hash-checked EUR archive.
    def word(pos):
        return struct.unpack_from('<I', data, pos)[0]

    table = archive + word(archive+24) + 8
    base = archive + word(archive+36) + 8 + word(table+8+12*index)
    info = base + 72
    if data[base:base+4] != b'CWAV' or data[info] != 2 or word(info+20) != 1:
        raise ValueError('Expected mono DSP ADPCM')
    coefficients = struct.unpack_from('<16h', data, info+52)
    pos = base + word(base+36) + 32
    count = word(info+12)
    samples = [0, 0]
    while len(samples) < count+2:
        header = data[pos]
        pair = (header >> 4)*2
        a, b = coefficients[pair:pair+2]
        for byte in data[pos+1:pos+8]:
            for nibble in (byte >> 4, byte & 15):
                residual = (nibble if nibble < 8 else nibble-16) << (header & 15)
                prediction = (1024+a*samples[-1]+b*samples[-2]) >> 11
                samples.append(max(-32768, min(32767, prediction+residual)))
        pos += 8
    return np.array(samples[2:count+2], float), word(info+4)


def templates(archive, *, bends=False):
    verify_archive(archive)
    for index in range(5):
        signal, rate = wave(archive, index)
        if bends:
            # CSEQ 0x283 varies pitch within semitones as well. Check
            # two common bend ranges separately from the original search.
            extent = {0: 30, 4: 5}.get(index, 0)
            pitches = [d/64 for d in range(-extent, extent+1) if d]
        else:
            pitches = range(-2, 3) if index == 0 else [0]
        for pitch in pitches:
            step = rate/RATE * 2**(pitch/12)
            ref = np.interp(np.arange(0, len(signal)-1, step), np.arange(len(signal)), signal)
            yield np.diff(ref)


def detect(stereo, refs):
    # Suppress dominant environmental frequencies using the same response
    # on both sides. Measure the best complete sample at any alignment.
    mix = np.diff(stereo.mean(axis=1))
    blocks = mix[:len(mix)//512*512].reshape(-1, 512)
    power = np.sqrt((abs(np.fft.rfft(blocks))**2).mean(axis=0))
    if not power.max() or not np.isfinite(power).all():
        raise ValueError('Invalid TV audio')
    power += .015*power.max()

    def whiten(x):
        scale = np.interp(np.linspace(0, 1, len(x)//2+1), np.linspace(0, 1, len(power)), power)
        return np.fft.irfft(np.fft.rfft(x)/scale, len(x))

    y = whiten(mix)
    size = 1 << (len(y)-1).bit_length()
    spectrum = np.fft.rfft(y, size)
    energy = np.r_[0, (y*y).cumsum()]
    best = 0
    for ref in refs:
        x = whiten(ref)
        x -= x.mean()
        n = len(x)
        product = spectrum*np.fft.rfft(x, size).conj()
        corr = np.fft.irfft(product, size)[:len(y)-n+1]
        norm = np.sqrt((x*x).sum()*np.maximum(energy[n:]-energy[:-n], 1))
        # Short samples have more chance correlations. Scale by the square
        # root of duration so they do not dominate the longer loops.
        best = max(best, float((corr/norm).max())*np.sqrt(n/RATE))
    return best


def measure(root, refs):
    with (ROOT/'docs/receivers.csv').open() as source:
        items = [int(r['item'], 16) for r in csv.DictReader(source) if r['kind'] == '41']
    if len(set(items)) != 20 or len(items) != 20:
        raise ValueError('TV catalogue changed')
    scores = {}
    levels = {}
    for run in (1309, 1310, 1776):
        for col, lab in enumerate('ABCD'):
            folder = root/f'azdense{lab}/user/sdmc/Vapecord'
            rows = trace(folder/f'Pa{run}.bin', TRIAL*10)
            audio = read(root/f'a{run}{lab}.pcm')
            house = run != 1776 and col < 2
            for i, item in enumerate(items[col%2::2]):
                trial = rows[i*TRIAL:(i+1)*TRIAL]
                gain = verify(trial, item, 11 if run == 1309 else 10)
                if house:
                    levels[run, item] = gain
                elif not np.allclose(levels[min(run, 1310), item], gain, atol=.001, rtol=0):
                    raise ValueError(f'{run} {lab} {item:04X} source mismatch')
                start = (105 if house else 76.2)+30.1*i
                sample = excerpt(audio, round(start*RATE), round((start+11.7)*RATE)-round(start*RATE))
                scores[run, col//2, item] = detect(sample, refs)
                if run == 1776:
                    off = excerpt(audio, round((start+14)*RATE), len(sample))
                    scores['off', col//2, item] = detect(off, refs)
    return np.array([[scores[run, pair, item] for run in (1309, 1310, 1776, 'off')
                      for pair in (0, 1)] for item in items])


def validate(scores):
    if scores.shape != (20, 8) or not np.isfinite(scores).all():
        raise ValueError('Invalid football comparison')
    if scores[:, [0, 1, 6, 7]].max() >= .1:
        raise ValueError('Football detected in a control')
    if scores[:, 2:6].min() < .1:
        raise ValueError('Missing football in a playback window')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    archive = args.archive.read_bytes()
    original = measure(args.root, list(templates(archive)))
    print('Original detections by column', (original >= .1).sum(axis=0))
    results = np.maximum(original, measure(args.root, list(templates(archive, bends=True))))
    print(results.round(4))
    print('Detections by column', (results >= .1).sum(axis=0))
    validate(results)
