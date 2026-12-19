"""Compare isolated EUR WA Azahar public bench and hammock entry and exit recordings."""
import argparse
from pathlib import Path

import numpy as np

from compare_pcm import RATE, correlation, isolated_ranges, read
from compare_turn_pickup import read as trace
from compare_motor import locate, measure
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


def check_hammock_pair(control, loaded, profile, close, across=False):
    index = 'UVYZ'.index(profile)
    side = index // 2
    exit_side = 1-side if across else side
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
            expected = [(entry, 185+side), (entry+(37 if side else 49), 187), (213, 194+exit_side), (250, 12)]
            if across:
                end = np.array(trial[-1][11:14], dtype='<u4').view('<f4')
                if not np.array_equal(end, [1392, 112, 977 if exit_side else 1039]):
                    raise ValueError(f'{profile} wrong landing position {end}')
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


def mixed_cues(audio, reference):
    """Locate both hammock cues independently against unfiltered town audio."""
    events = []
    gains = []
    for window in isolated_ranges(reference, 8)[:2]:
        cue = reference[window]
        positions = locate(cue, audio)
        if len(positions) != 4 or positions[0] < 15*RATE or positions[-1]+len(cue)+RATE > len(audio):
            raise ValueError(f'Expected four complete cue windows, got {positions}')
        events.append(positions)
        signal = np.diff(cue.astype(float), axis=0)
        for pos in positions:
            mixed = np.diff(audio[pos:pos+len(cue)].astype(float), axis=0)
            gain, _ = measure(signal, mixed)
            gains.append(gain)
    entry, leave = np.array(events)/RATE
    if np.any(abs(leave-entry-142/30) > .1) or np.any(abs(np.diff(entry)-400/30) > .1):
        raise ValueError('Unexpected spacing between hammock cues')
    return np.array(gains)


def compare_crossings(root):
    gains = []
    for profile in 'UVYZ':
        folder = root / f'azdense{profile}/user/sdmc/Vapecord'
        runs = (1888, 1889)
        control, loaded = [trace(folder/f'Pa{v}.bin', 1600) for v in runs]
        check_hammock_pair(control, loaded, profile, close=True, across=True)
        reference = read(root/f'bench1884{profile}.pcm')
        gains.append([mixed_cues(read(root/f'bench{v}{profile}.pcm'), reference) for v in runs])
    baseline, dense = np.array(gains).transpose(1, 0, 2, 3)
    # Compare repeated plays separately for each profile, cue and stereo channel.
    ratios = np.median((dense/baseline).reshape(len(gains), 2, 4, 2), axis=2)
    delta = abs(dense-baseline).max()
    if delta > .15 or np.any(abs(ratios-1) > .05):
        raise ValueError(f'Hammock level change, maximum difference {delta}, median ratios {ratios}')
    print(f'{len(gains)*8} hammock cue pairs, projected gain {baseline.min():.4f} to {baseline.max():.4f} '
          f'control, {dense.min():.4f} to {dense.max():.4f} loaded, maximum difference {delta:.4f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--crossings', action='store_true', help='Check opposite exits in the full mix')
    mode.add_argument('--hammock', action='store_true', help='Compare public hammock approaches instead')
    args = parser.parse_args()
    if args.crossings:
        compare_crossings(args.root)
    elif args.hammock:
        compare_hammock(args.root)
    else:
        compare(args.root)
