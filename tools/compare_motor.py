"""Measure the mower motor in muted, private 32,728 Hz stereo captures."""
import argparse
from pathlib import Path

import numpy as np

from compare_pcm import RATE, align, correlation, isolated_ranges, read as pcm
from compare_turn_pickup import read
from compare_wheels import MOTOR, starts


def locate(reference, audio, rate=RATE):
    """Match a short attack, never aligning the tail separately."""
    query = np.diff(reference.astype(float), axis=0).mean(axis=1)
    query -= query.mean()
    energy = query @ query
    if not energy:
        raise ValueError('Silent reference')
    signal = np.diff(audio.astype(float), axis=0).mean(axis=1)
    n = len(query)
    peaks = []
    # Bounded FFT memory, including for longer recordings.
    size = 1 << (max(4*n, 2**18)-1).bit_length()
    template = np.fft.rfft(query, size).conj()
    for base in range(0, len(signal)-n+1, size-n+1):
        block = signal[base:base+size]
        dots = np.fft.irfft(np.fft.rfft(block, size)*template, size)[:len(block)-n+1]
        squares = np.r_[0, np.cumsum(block*block)]
        scores = dots/np.sqrt(energy*(squares[n:]-squares[:-n]).clip(min=1))
        while scores.size:
            i = int(scores.argmax())
            if scores[i] < .25:
                break
            peaks.append((float(scores[i]), base+i))
            scores[max(0, i-rate//2):i+rate//2+1] = 0
    found = []
    for _, pos in sorted(peaks, reverse=True):
        if all(abs(pos-other) > rate//2 for other in found):
            found.append(pos)
    return sorted(found)


def measure(reference, sample):
    """Require the expected phase and amplitude in each channel separately."""
    energy = (reference*reference).sum(axis=0)
    if not np.all(energy > 0) or sample.shape != reference.shape:
        raise ValueError('Incomplete or silent motor reference')
    gain = (sample*reference).sum(axis=0)/energy
    score = float(min(correlation(reference, sample)))
    # The attack fixes the alignment for the entire move. Even in a loud mix
    # the matching waveform must beat every circular shift, in both channels.
    phase = np.fft.irfft(np.fft.rfft(sample, axis=0)*np.fft.rfft(reference, axis=0).conj(),
                         len(reference), axis=0)
    if not np.all((gain > .65) & (gain < 1.35)) or not np.all(phase[0] > phase[1:].max(axis=0)):
        raise ValueError(f'Motor differs, channel gains {gain}, score {score:.3f}')
    return gain, score


def windows(audio, positions):
    n = round(1.2*RATE)
    if not positions or positions[-1]+n >= len(audio):
        raise ValueError('Missing motor window')
    return np.array([np.diff(audio[i:i+n+1].astype(float), axis=0) for i in positions])


def isolate_background(root, house, town):
    # R1715 C only moved sideways. Search its matching time window for
    # outdoor audio independent of the R1724 D motor (fourth attack).
    cut = slice(round(1.1*RATE), round(1.2*RATE))
    ref = house[cut]
    mixed = town[3][cut]
    isolate(root, ref, mixed, round(102*RATE))


def isolate(root, ref, mixed, centre):
    control = pcm(root/'mow1715C.pcm')
    rows = read(root/'azdenseC/user/sdmc/Vapecord/Pa1715.bin', 1100)
    if any(MOTOR in row[6:9] for row in rows) or locate(
            pcm(root/'mow1715D.pcm')[-round(66.59*RATE):-round(66.14*RATE)], control):
        raise ValueError('Motor in side control')
    background = np.diff(control[centre-2*RATE:centre+2*RATE].astype(float), axis=0)
    residual = mixed-ref
    pos = align(residual, background)
    other = background[pos:pos+len(ref)]
    # Reject a second copy of the in-phase motor. An anticorrelated
    # transient can mask the motor in the original mixture.
    if min(correlation(other, residual)) < .98 or max(correlation(other, ref)) > .1:
        raise ValueError('Unmatched or contaminated background')
    clean = mixed-other
    gain, score = measure(ref, clean)
    if score < .98 or max(abs(gain-1)) > .02:
        raise ValueError('Unresolved motor tail after control subtraction')
    print(f'Control offset {centre-2*RATE+pos}, isolated minimum correlation {score:.3f}')


def time_sample(row):
    return ((row[5] << 32) | row[8])/268123480


def time_handles(rows, ticks):
    lengths = []
    for start in ticks:
        stop = next((i for i in range(start+1, len(rows)) if rows[i][6] != MOTOR), None)
        if stop is None or rows[start][6] != MOTOR:
            raise ValueError('Incomplete motor handle')
        times = np.array([time_sample(row) for row in rows[start:stop+1]])
        if not np.all(np.diff(times) > 0):
            raise ValueError('Nonmonotonic game clock')
        lengths.append((stop-start, times[-1]-times[0], np.diff(times).max()))
    return np.array(lengths)


def isolated_error(reference, sample):
    """Bound both channels separately through the quiet final decay."""
    if sample.shape != reference.shape or len(sample) != 61365:
        raise ValueError('Truncated or extended isolated motor')
    errors = []
    edges = [0, round(1.1*RATE), round(1.2*RATE), round(1.4*RATE), len(sample)]
    for left, right in zip(edges, edges[1:]):
        segment = reference[left:right].astype(float)
        energy = np.linalg.norm(segment, axis=0)
        if not np.all(energy):
            raise ValueError('Silent motor reference')
        errors.append(max(np.linalg.norm(sample[left:right]-segment, axis=0)/energy))
    if max(errors) > .05:
        raise ValueError(f'Isolated motor differs by window {errors}')
    return max(errors)


def isolated(root):
    ticks = [354, 504, 954, 1104, 1254]
    reference = None
    for run, delays in ((1732, [0, .16, .31, .35, .39]),
                        (1733, [.355, .36, .365, .37, .375])):
        for lab in 'ABCD':
            rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', 1480)
            if [t for t, cue in starts(np.asarray(rows)) if cue == MOTOR] != ticks:
                raise ValueError('Unexpected motor sequence')
            lengths, seconds, gaps = time_handles(rows, ticks).T
            if (np.any(gaps < delays) or np.any(gaps > np.array(delays)+.1)
                    or min(seconds) < 1.2 or max(seconds) > 1.4):
                raise ValueError('Wrong motor delay or lifetime')
            audio = pcm(root/f'mow{run}{lab}.pcm')
            regions = isolated_ranges(audio, len(ticks))
            clips = [audio[s] for s in regions]
            positions = [s.start for s in regions]
            times = [time_sample(rows[t]) for t in ticks]
            if max(abs(np.diff(positions)/RATE-np.diff(times))) > .01:
                raise ValueError('Motor spacing diverges from game time')
            if reference is None:
                reference = clips[0]
            errors = [isolated_error(reference, clip) for clip in clips]
            print(f'R{run}{lab} handles {lengths.astype(int).tolist()}, '
                  f'exact {errors.count(0)}/5, largest relative error {max(errors):.4f}')


def baseline(root):
    trials = []
    ticks = [354, 504, 954, 1104, 1254]
    for lab in 'ABCDUVYZ':
        rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa1725.bin', 1480)
        if [t for t, cue in starts(np.asarray(rows)) if cue == MOTOR] != ticks:
            raise ValueError('Unexpected baseline starts')
        trials.extend(time_handles(rows, ticks))
    frames, duration, gaps = np.asarray(trials).T
    if min(duration) < 1.2 or max(duration) > 1.4 or max(gaps) > .1:
        raise ValueError('Unexpected baseline duration or delay')
    print(f'R1725 {len(frames)} starts, {min(frames):.0f}–{max(frames):.0f} updates, '
          f'{min(duration):.3f}–{max(duration):.3f} seconds')


def delayed(root, run, house, reference):
    ticks = [354, 504, 954, 1104, 1254]
    delays = [0, .16, .31, .35, .39] if run == 1726 else [.355, .36, .365, .37, .375]
    reviews = []
    repeated = 0
    for lab in 'ABCD':
        rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', 1480)
        if [t for t, cue in starts(np.asarray(rows)) if cue == MOTOR] != ticks:
            raise ValueError('Missing or extra motor cue')
        lengths, seconds, gaps = time_handles(rows, ticks).T
        if not np.all((seconds >= 1.2) & (seconds <= 1.4)):
            raise ValueError(f'Unexpected elapsed time in {run}{lab}')
        if np.any(gaps < delays) or np.any(gaps > np.array(delays)+.1):
            raise ValueError('Missing or excessive controlled delay')
        if lab in "CD":
            repeated += int((lengths == 28).sum())
        audio = pcm(root/f'mow{run}{lab}.pcm')
        positions = locate(reference, audio)
        times = [time_sample(rows[t]) for t in ticks]
        if len(positions) != len(ticks) or np.max(abs(np.diff(positions)/RATE-np.diff(times))) > .01:
            raise ValueError('Motor recording diverges from emulated time')
        for i, shot in enumerate(windows(audio, positions)):
            for start, end in ((0, .4), (.4, .8), (.8, 1.1), (1.1, 1.2)):
                cut = slice(round(start*RATE), round(end*RATE))
                try:
                    measure(house[cut], shot[cut])
                except ValueError:
                    if start != 1.1:
                        raise
                    if lab in 'AB':
                        reviews.append((lab, ticks[i], start))
                        continue
                    offset = positions[i] + cut.start
                    isolate(root, house[cut], shot[cut], offset)
        print(f'{run}{lab} updates {lengths.astype(int).tolist()}, '
              f'{min(seconds):.3f}–{max(seconds):.3f} seconds')
    if run == 1727 and not repeated:
        raise ValueError('Missing outdoor 28-update case')
    return reviews


def compare(root, run):
    if run == 1723:
        count, ticks = 1080, [354, 396, 438, 480, 569, 613, 827, 869]
    else:
        count, ticks = 1480, [354, 504, 954, 1104, 1254]
    control = pcm(root/'mow1715D.pcm')
    reference = control[-round(66.59*RATE):-round(66.14*RATE)]
    groups, lengths = [], []
    for lab in 'ABCD':
        rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', count)
        if [t for t, cue in starts(np.asarray(rows)) if cue == MOTOR] != ticks:
            raise ValueError(f'{run}{lab} game motor timing')
        lengths.extend(next(i-t for i in range(t+1, count) if rows[i][6] != MOTOR) for t in ticks)
        audio = pcm(root/f'mow{run}{lab}.pcm')
        positions = locate(reference, audio)
        if len(positions) != len(ticks):
            raise ValueError(f'{run}{lab} found {len(positions)} of {len(ticks)} motors')
        gaps = np.diff(positions)/RATE
        if np.max(abs(gaps/np.diff(ticks)*30-1)) > .15:
            raise ValueError(f'{run}{lab} sound spacing')
        groups.append(windows(audio, positions))
    house = np.median(np.vstack(groups[:2]), axis=0)
    town = np.vstack(groups[2:])
    if run == 1724:
        isolate_background(root, house, groups[3])
    print(f'R{run} handle range {min(lengths)}–{max(lengths)} updates')
    for start, end in ((0, .4), (.4, .8), (.8, 1.1), (1.1, 1.2)):
        cut = slice(round(start*RATE), round(end*RATE))
        gains, scores = zip(*(measure(house[cut], sample[cut]) for sample in town))
        print(f'{start:.1f}–{end:.1f}s gain {np.min(gains):.3f}–{np.max(gains):.3f}, '
              f'minimum correlation {min(scores):.3f}')
        for i, score in enumerate(scores):
            if score <= .12:
                print(f'Low correlation in {"CD"[i//len(ticks)]} at update {ticks[i%len(ticks)]}, review mix')
    return np.vstack(groups[:2])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    isolated(root)
    baseline(root)
    clean = np.vstack([compare(root, trial) for trial in (1723, 1724)])
    house = np.median(clean, axis=0)
    reference = pcm(root/'mow1715D.pcm')[-round(66.59*RATE):-round(66.14*RATE)]
    for trial in (1726, 1727):
        reviews = delayed(root, trial, house, reference)
        if reviews:
            print(f'Indoor tails requiring review in {trial}: {reviews}')
