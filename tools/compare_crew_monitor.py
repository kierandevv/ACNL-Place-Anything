"""Check recurring crew's monitor sound in isolated EUR WA recordings."""
import argparse
from pathlib import Path

import numpy as np

from compare_eject import read
from compare_pcm import RATE, read as pcm

CUE = 0x010008fe


def requests(rows, start, stop):
    # Either native slot can own the next beep. A slot switch can occur
    # without an intervening silent update, including with the same cue.
    result = []
    for t in range(start, stop):
        for k in (8, 9):
            row, prev = rows[t], rows[t-1]
            if row[k] == CUE and (prev[k] != CUE or row[k+2] != prev[k+2]):
                handle = row[k+2]
                if not handle:
                    raise ValueError('Missing sound handle')
                end = next((i for i in range(t+1, len(rows)) if handle not in rows[i][10:12]), None)
                if end is None:
                    raise ValueError('Unfinished handle')
                result.append((t, end-t))
    return result


def after_restart(audio):
    active = np.flatnonzero(audio.any(axis=1))
    active = active[active > 30*RATE]
    pause = np.flatnonzero(np.diff(active) > 2*RATE)
    if len(pause) != 1 or len(audio)-active[-1] < RATE:
        raise ValueError('Expected two complete powered intervals')
    samples = active[pause[0]+1:]
    edges = np.flatnonzero(np.diff(samples) > .01*RATE)
    return [(int(x[0]), audio[x[0]:x[-1]+1]) for x in np.split(samples, edges+1)]


def measure(audio, events, starts):
    # Anchor the trace using the first twelve complete starts. Two
    # successive beeps can overlap, so measure later windows by time.
    origin = np.median([s/RATE-t*.033426 for (s, _), (t, _) in zip(starts[:12], events)])
    amplitudes = []
    for t, _ in events:
        center = round((origin+t*.033426+.17)*RATE)
        segment = audio[center-980:center+980]
        if len(segment) != 1960:
            raise ValueError('Truncated recording')
        amplitudes.append(np.sqrt((segment.astype(float)**2).mean()))
    if min(amplitudes) < 150 or not 280 < np.median(amplitudes) < 320:
        raise ValueError('Missing or attenuated monitor beep')
    return np.median(amplitudes)


def durations(starts, events):
    # The final request at Y is shortened by pickup. Two gaps in D
    # were too short to split at ten milliseconds of silence.
    lengths, handles = [], []
    i = 0
    for _, sound in starts[:-1]:
        if len(sound) > .70*RATE:
            i += 2
            continue
        if i >= len(events):
            raise ValueError('Too many isolated sounds')
        handles.append(events[i][1])
        lengths.append(len(sound)/RATE)
        i += 1
    if i != len(events) or len(lengths) < 87:
        raise ValueError('Missing monitor recordings')
    groups = np.rint((np.array(lengths)-.290)/.063)
    if set(groups) != set(range(7)) or max(abs(lengths-(.290+.063*groups))) > .012:
        raise ValueError('Unexpected monitor durations')
    correlation = np.corrcoef(handles, lengths)[0, 1]
    if not correlation > .85:
        raise ValueError('Handle times no longer follow recording lengths')
    return len(handles), correlation


def verify(root, run, lab):
    restart = run == 1845
    rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', 2400 if restart else 3200)
    carried = restart and lab in 'BD'
    start = 1200 if restart else 800
    pickup = 2300 if restart else 3000
    stop = 1720 if carried else pickup
    if any(row[0] != 0x2e57 or row[14] != (3 if lab in 'AB' else 0) for row in rows):
        raise ValueError('Wrong room or model')
    if rows[pickup][15] != 2048 or rows[pickup+1][2] != 0x2e57:
        raise ValueError('Missing monitor pickup')
    if carried:
        expected = list(range(1214 if lab == 'B' else 1396, stop, 24))
    else:
        press = 1720 if restart else 800
        expected = [press+19, *range(press+40, stop, 24)]
    events = requests(rows, start, stop)
    if [tick for tick, _ in events] != expected:
        raise ValueError(f'Unexpected monitor cadence in R{run} {lab}')
    audio = pcm(root/f'a{run}{lab}.pcm')
    starts = after_restart(audio)
    level = measure(audio, events, starts)
    print(f'R{run} {lab} {len(events)} requests, median RMS {level:.2f}')
    if not restart:
        count, corr = durations(starts, events)
        print(f'{count} complete individual sounds, duration correlation {corr:.3f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    for run in (1845, 1846):
        for lab in 'ABCD':
            verify(root, run, lab)
