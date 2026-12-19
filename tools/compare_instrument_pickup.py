"""Check tabletop pickup during live instrument notes on private EUR WA profiles."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, align, correlation, isolated_ranges, read as pcm

SPAN = 1240
CONTROLS = tuple(range(540, 920, 60))
GAPS = {1820: range(8, 29, 4), 1821: range(8, 29, 4), 1822: range(4, 8)}


def trial(rows, item, gap, outside, cue):
    starts = (*CONTROLS, 1000-gap)
    held = {t+d for t in starts for d in (0, 1)}
    for tick in range(540, SPAN):
        r = rows[tick]
        button = 2048 if 1000 <= tick < 1004 or 1140 <= tick < 1144 else int(tick in held)
        pocket = item if 1004 <= tick < 1090 else 0x29f0 if tick >= 1141 else 0x7ffe
        phase = 2 if tick < 1004 else 6 if tick < 1011 else 999
        if (r[0], r[2], r[7], r[12], r[15]) != (0x29f0, pocket, item, phase, button):
            raise ValueError(f'Wrong controller, pickup or actor at {tick}')
        if tick < 1011 and (not r[9] or not r[10] or (cue and r[11] != cue)):
            raise ValueError('Missing instrument, cue or support')
        if tick < 1004 and (r[13] == 0) != (tick-1 in starts):
            raise ValueError(f'Unexpected note clock at {tick}')
        if 1004 <= tick < 1011 and r[13] != gap+2+outside:
            raise ValueError('Pickup clock changed, recheck audio')
        if 1002 <= tick < 1032 and r[4] != 166:
            raise ValueError('Missing tabletop pickup pose')
    if any(not rows[t+1][8] for t in starts):
        raise ValueError('Missing note handle')
    return [(t, rows[t+1][5]) for t in starts]


def waveform(x, ref):
    if len(x) != len(ref) or len(x) < 2000:
        raise ValueError('Changed note duration')
    if not np.array_equal(x[-2000:], ref[-2000:]):
        raise ValueError('Different end of note')
    score = float(correlation(x, ref).min())
    error = np.linalg.norm(x.astype(float)-ref)/np.linalg.norm(ref.astype(float))
    if not score > .999 or not error < .03:
        raise ValueError('Waveform changed')
    return score, float(error)


def overlap(clip, first, second, gap):
    # Remove the first solo before locating the second attack. With two
    # identical pitches, aligning against the full mix can find attack one.
    n = len(clip)
    if n < len(first) or n < len(second):
        raise ValueError('Short double strike')
    residual = clip.astype(float)
    residual[:len(first)] -= first
    delay = align(second[:5000], residual[:round((gap*.033426+.06)*RATE)+5000])
    if abs(delay/RATE-gap*.033426) > .02 or delay+len(second) > n:
        raise ValueError('Incorrect second onset or truncated note')
    residual[delay:delay+len(second)] -= second
    error = np.linalg.norm(residual)/np.linalg.norm(clip.astype(float))
    if not error < .03:
        raise ValueError(f'Unexpected overlapping notes ({error:.3%})')
    return error


def double_strikes(root, pair, item, cue, controls):
    logs = [read(root/f'azdense{n}/user/sdmc/Vapecord/Pa1823.bin', 6*SPAN) for n in pair]
    for a, b in zip(*logs):
        if a[1] % SPAN >= 540 and any(a[k] != b[k] for k in (2, 4, 6, 7, 12, 14, 15)):
            raise ValueError('Double strike state mismatch')
    errors = []
    for n, log in zip(pair, logs):
        audio = pcm(root/f'a1823{n}.pcm')
        bursts = isolated_ranges(audio, 30)
        for i, window in enumerate(bursts):
            trial_index, block = divmod(i, 5)
            gap = 2+2*trial_index
            tick = SPAN*trial_index+540+100*block
            notes = []
            for d, row in enumerate(log[tick:tick+60]):
                if (row[7] != item or row[11] != cue or row[12] != 2 or
                        row[15] != int(d in (0, gap)) or (row[13] == 0) != (d in (1, gap+1))):
                    raise ValueError('Wrong double strike')
                if d in (1, gap+1):
                    if not row[8] or row[8] == log[tick+d-1][8]:
                        raise ValueError('No fresh voice')
                    notes.append(controls[row[5]])
            errors.append(overlap(audio[window], *notes, gap))
    print(f'{item:04X} {len(errors)} overlapping pairs, peak relative error {max(errors):.3%}')


def piano_controls(root, controls):
    for n in 'ABCD':
        rows = read(root/f'azdense{n}/user/sdmc/Vapecord/Pa1824.bin', 5*SPAN)
        audio = pcm(root/f'a1824{n}.pcm')
        windows = isolated_ranges(audio, 60)
        for i, window in enumerate(windows):
            j, k = divmod(i, 12)
            tick = j*SPAN+540+37*k
            row = rows[tick+1]
            if (rows[tick][15] != 1 or row[7] != 0x2ed6 or row[11] != 0x01000969 or
                    not row[8] or row[13] != 0 or rows[j*SPAN+1004][2] != 0x2ed6):
                raise ValueError('Invalid piano control')
            controls.setdefault(row[5], audio[window])


def analyze(root):
    banks = {}
    checks = []
    matched = 0
    for pair, item, cue in (('AC', 0x2bed, 0x01000890), ('BD', 0x2ed6, 0x01000969)):
        regular, pickups = [], []
        for run, gaps in GAPS.items():
            logs = [read(root/f'azdense{n}/user/sdmc/Vapecord/Pa{run}.bin', SPAN*len(gaps))
                    for n in pair]
            for i, gap in enumerate(gaps):
                room, town = [log[i*SPAN:(i+1)*SPAN] for log in logs]
                if any(a[k] != b[k] for a, b in zip(room[540:], town[540:])
                       for k in (2, 4, 6, 7, 12, 14, 15)):
                    raise ValueError(f'R{run} {pair} gap {gap} actor, clip, gain or pocket mismatch')
            for outside, (n, log) in enumerate(zip(pair, logs)):
                events = []
                for i, gap in enumerate(gaps):
                    notes = trial(log[i*SPAN:(i+1)*SPAN], item, gap, outside,
                                  cue if run != 1820 else None)
                    events.extend((i*SPAN+t, pitch, t > 900) for t, pitch in notes)
                if run == 1820:
                    continue  # Unfiltered control checks game state only.
                audio = pcm(root/f'a{run}{n}.pcm')
                bursts = isolated_ranges(audio, len(events))
                for i, ((tick, pitch, pickup), window) in enumerate(zip(events, bursts)):
                    if i and abs((window.start-bursts[i-1].start)/RATE -
                                 (tick-events[i-1][0])*.033426) > .08:
                        raise ValueError('Audio onset spacing differs from input')
                    (pickups if pickup else regular).append((n, pitch, audio[window]))
        controls = {}
        for _, pitch, clip in regular:
            controls.setdefault(pitch, clip)
        if item == 0x2ed6:
            piano_controls(root, controls)
        double_strikes(root, pair, item, cue, controls)
        banks[item] = controls
        for n, pitch, clip in pickups:
            # Use every matching pitch from the other scene. Some house
            # controls have only a local uninterrupted note of that pitch.
            refs = [x for lab, key, x in regular if lab != n and key == pitch]
            if refs:
                matched += 1
            elif n in 'CD':
                raise ValueError('Missing indoor reference for outdoor pickup')
            else:
                refs = [x for lab, key, x in regular if lab == n and key == pitch]
            if not refs:
                raise ValueError('No matching pitch')
            checks.extend(waveform(clip, x) for x in refs)
    print(f'{matched} cross-scene pickups, {len(checks)} comparisons, '
          f'minimum correlation {min(c for c, _ in checks):.6f}, '
          f'maximum relative error {max(e for _, e in checks):.3%}')
    return banks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    analyze(parser.parse_args().root)
