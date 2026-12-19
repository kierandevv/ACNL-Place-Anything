"""Compare isolated EUR WA Azahar public bench and hammock entry and exit recordings."""
import argparse
from pathlib import Path

import numpy as np

from compare_pcm import RATE, correlation, isolated_ranges, read
from compare_turn_pickup import read as trace
from compare_ground_changes import MASKS


def compare_take(reference, sample):
    # Preserve any low-level tail. Compare equal time windows padded with silence.
    length = max(len(reference), len(sample))
    a, b = (np.pad(x.astype(float), ((0, length-len(x)), (0, 0))) for x in (reference, sample))
    corr = correlation(a, b)
    gain = 20*np.log10(np.linalg.norm(b, axis=0)/np.linalg.norm(a, axis=0))
    if not np.isfinite(gain).all() or not np.isfinite(corr).all():
        raise ValueError('Invalid channel')
    return float(gain.min()), float(gain.max()), float(corr.min()), len(sample)-len(reference)


def compare(root):
    results = []
    for i, profile in enumerate('UVYZ'):
        folder = root / f'azdense{profile}/user/sdmc/Vapecord'
        for first, fixed in ((1877, 1882), (1879, 1883)):
            runs = (first, first+1, fixed)
            rows = [trace(folder/f'Pa{v}.bin', 1280) for v in runs]
            for t, ref in enumerate(rows[0]):
                if ref[5] or any(r[t][5] != (MASKS[i] & ~0x80) for r in rows[1:] if t >= 63):
                    raise ValueError('Wrong layout or control')
                if any(r[t][:5] != ref[:5] or r[t][11:] != ref[11:] for r in rows[1:]):
                    raise ValueError(f'Player or input mismatch at {t}')
            sounds = [read(root/f'bench{v}{profile}.pcm') for v in runs]
            windows = [isolated_ranges(sound, 8) for sound in sounds]
            for slices in zip(*windows):
                a, old, new = (sound[s] for sound, s in zip(sounds, slices))
                before, after = compare_take(a, old), compare_take(a, new)
                if before[0] < 1.5:
                    raise ValueError('Missing original level increase')
                if after[0] < -.05 or after[1] > .05 or after[2] < .9999 or after[3]:
                    raise ValueError(f'R{fixed} {profile} level, waveform or duration changed {after}')
                results.append((before, after))
    for title, group in zip(('Before', 'After'), zip(*results)):
        low, high, corr, tail = np.asarray(group).T
        print(f'{title} {len(group)} cues, gain {low.min():+.4f} to {high.max():+.4f} dB, '
              f'minimum correlation {corr.min():.7f}, duration difference {tail.min():g} to {tail.max():g} samples at {RATE} Hz')


def check_hammock_pair(control, loaded, profile, close):
    index = 'UVYZ'.index(profile)
    side = index // 2
    for t, (a, b) in enumerate(zip(control, loaded)):
        if a[5] or (t >= 67 and b[5] != (MASKS[index] & ~0x80)):
            raise ValueError(f'{profile} unexpected hammock layout at {t}')
        if a[:4] != b[:4] or a[2] != index+1 or a[0] != t//400 or a[8] != 0x206b or b[8] != 0x206b:
            raise ValueError(f'{profile} input or hammock mismatch at {t}')
        # The long northeast route starts on record 6. Compare it from contact.
        overlap = side and not close and t//400 % 2
        if overlap and 42 <= t%400 < 63:
            continue
        ref = control[t+2] if overlap and 63 <= t%400 < 104 else a
        if ref[4] != b[4] or ref[11:] != b[11:]:
            raise ValueError(f'{profile} player mismatch at {t}')
    for rows in (control, loaded):
        for j in range(4):
            trial = rows[j*400:(j+1)*400]
            clips = [(t, r[4]) for t, r in enumerate(trial) if not t or r[4] != trial[t-1][4]]
            entry = 54 if close else 67
            if not close and side and j%2 and rows is loaded:
                entry -= 2
            expected = [(entry, 185+side), (entry+(37 if side else 49), 187), (213, 194+side), (250, 12)]
            if clips[-4:] != expected:
                raise ValueError(f'{profile} hammock clips {clips}')
            starts = [(t, r[k]) for t, r in enumerate(trial) for k in (9, 10)
                      if r[k] and (not t or r[k] != trial[t-1][k])]
            if starts != [(entry+17, 0x100095a), (213, 0x100095b)]:
                raise ValueError(f'{profile} hammock starts {starts}')


def compare_hammock(root):
    results = []
    for profile, first in [(n, 1884) for n in 'UVYZ'] + [(n, 1886) for n in 'YZ']:
        folder = root / f'azdense{profile}/user/sdmc/Vapecord'
        runs = (first, first+1)
        control, loaded = [trace(folder/f'Pa{v}.bin', 1600) for v in runs]
        check_hammock_pair(control, loaded, profile, first == 1886)
        sounds = [read(root/f'bench{v}{profile}.pcm') for v in runs]
        windows = [isolated_ranges(sound, 8) for sound in sounds]
        for slices in zip(*windows):
            result = compare_take(*(sound[s] for sound, s in zip(sounds, slices)))
            if result[0] < -.05 or result[1] > .05 or result[2] < .9999 or result[3]:
                raise ValueError(f'{profile} hammock audio mismatch {result}')
            results.append(result)
    low, high, corr, _ = np.asarray(results).T
    print(f'Hammock {len(results)} cues, gain {low.min():+.4f} to {high.max():+.4f} dB, '
          f'minimum correlation {corr.min():.7f}, identical durations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--hammock', action='store_true', help='Compare public hammock approaches instead')
    args = parser.parse_args()
    if args.hammock:
        compare_hammock(args.root)
    else:
        compare(args.root)
