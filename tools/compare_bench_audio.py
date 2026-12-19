"""Compare isolated EUR WA Azahar public bench entry and exit recordings."""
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
