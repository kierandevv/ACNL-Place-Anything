"""Compare naturally matching notes in private EUR WA Azahar recordings."""
import argparse
import csv
from pathlib import Path
from struct import Struct

import numpy as np

from compare_eject import read
from compare_pcm import align, RATE, read as pcm
from compare_receiver_audio import excerpt
from compare_world_audio import attacks

ROOT = Path(__file__).resolve().parents[1]
SPAN = 1040
TAPS = range(300, 960, 60)
BANKS = {0x2ed6: 0, 0x2f91: 1, 0x2fa0: 2, 0x2f86: 3,
         0x2fa1: 4, 0x2fa6: 5, 0x2ee6: 6}
RETEST = (0x2ed6, 0x2ee6, 0x2f86, 0x2f91, 0x2fa0, 0x2fa1,
          0x2fa6, 0x2bf0, 0x2be4, 0x2ab7, 0x2e75, 0x2f9f)


def whiten(stereo):
    # Short overlapping frames reduce interference from tonal background
    # music. Retain one common timing for both channels in the mono sum.
    signal = np.diff(stereo.mean(axis=1))
    window = np.sqrt(np.hanning(512))
    padded = np.pad(signal, (256, 512))
    frames = np.lib.stride_tricks.sliding_window_view(padded, 512)[::256]
    spectrum = np.fft.rfft(frames*window)
    level = abs(spectrum)
    floor = max(.5*np.median(level), .001*level.max(), 1e-6)
    decoded = np.fft.irfft(spectrum/(level+floor))*window
    return (decoded[1:, :256]+decoded[:-1, 256:]).ravel()[:len(signal)]


def match(x, y):
    delay = align(x[:, None], y[:, None])
    clip = y[delay:delay+len(x)]
    return float(np.dot(x, clip)/max(np.linalg.norm(x)*np.linalg.norm(clip), 1e-10))


def compare(room, town, indoor, outdoor, start, lag):
    # Match the signed note actually selected by the chord tracker. Never
    # compare different pitches just because the player pressed A together.
    scores = []
    controls = []
    for t in TAPS:
        same = [u for u in TAPS if room[u+1][8] == town[t+1][8]]
        if not same:
            continue
        index = round((start+.033426*t)*RATE)
        sample = whiten(excerpt(outdoor, index, 7600))
        control = whiten(excerpt(outdoor, index-30000, 7600))
        for u in same:
            centre = start+lag+.033426*u
            ref = whiten(excerpt(indoor, round((centre-.19)*RATE), 7600+round(.38*RATE)))
            scores.append(match(sample, ref))
            controls.append(match(control, ref))
    if not scores:
        raise ValueError('No shared pitch')
    return max(scores), max(controls)


def inspect(root, run, items, times):
    scores = {}
    for col, pair in enumerate(('AC', 'BD')):
        paths = [root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin' for lab in pair]
        logs = [read(path, len(items)//2*SPAN) for path in paths]
        audio = [pcm(root/f'a{run}{lab}.pcm') for lab in pair]
        base, lag = times[col]
        for j, item in enumerate(items[col::2]):
            room, town = [log[j*SPAN:(j+1)*SPAN] for log in logs]
            attacks(room, town, item, 960, first=300)
            if run >= 1794 and item in BANKS:
                bit = 1 << BANKS[item]
                if any(not row[3] & bit for row in town[300:960]):
                    raise ValueError(f'{item:04X} missing registered bank')
                if any(room[t+1][11] != town[t+1][11] or not room[t+1][11] for t in TAPS):
                    raise ValueError(f'{item:04X} wrong instrument cue')
            start = base+j*(.017+SPAN*.033426)
            result = compare(room, town, *audio, start, lag)
            print(f'R{run} {item:04X} note {result[0]:.3f} control {result[1]:.3f}')
            scores.setdefault(item, []).append(result)
    return scores


def rapid_pair(room, town, item, presses):
    held = {t for start, length in presses.items() for t in range(start, start+length)}
    if len(room) != SPAN or len(town) != SPAN:
        raise ValueError('Missing rapid instrument trial')
    for tick in range(960, SPAN):
        expected = (0x7ffe if tick == 960 else item, 2048 if tick < 965 else 0,
                    37 if 962 <= tick < 988 else 12)
        for row in (room[tick], town[tick]):
            if (row[2], row[7], row[12]) != expected:
                raise ValueError(f'{item:04X} rapid trial pickup mismatch at {tick}')
    for tick in range(300, 960):
        a, b = room[tick], town[tick]
        if (a[0] != item or a[2] != 0x7ffe or
                a[7] != (tick in held) or a[13] != 2 or
                any(a[k] != b[k] for k in (0, 1, 2, 5, 7, 10, 12, 13, 15))):
            raise ValueError(f'{item:04X} rapid input, state or clip mismatch at {tick}')
        if item in BANKS and not b[3] & (1 << BANKS[item]):
            raise ValueError('Rapid trial bank missing')
        if tick-1 in presses:
            if a[10] or not a[6] or not b[6] or not a[11] or a[11] != b[11]:
                raise ValueError(f'{item:04X} missing or wrong note at {tick}')
            if a[6] == room[tick-1][6] or b[6] == town[tick-1][6]:
                raise ValueError(f'{item:04X} stale instrument voice at {tick}')
        elif tick > 300 and not a[10]:
            raise ValueError('Unexpected extra note')
    return len(presses)


def rapid(root, catalog):
    extra = [item for item in catalog if item not in RETEST]+[0x2ab7]
    if len(extra) != 24 or len(catalog) != 35 or len(set(catalog)) != 35:
        raise ValueError('Instrument list changed')
    single_poll = (0x2bee, 0x2cf0, 0x2ee6, 0x2ed6)
    for run, order in ((1808, RETEST[:2]), (1809, RETEST), (1810, extra), (1811, single_poll)):
        total = 0
        for col, pair in enumerate(('AC', 'BD')):
            items = order[col::2]
            logs = [read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', len(items)*SPAN)
                    for lab in pair]
            if run == 1811:
                presses = {300+100*k+d: 1 for k in range(6) for d in range(0, 70, 2+k)}
            elif run >= 1809:
                presses = {300+100*k+d: 2 for k in range(6) for d in range(0, 70, 4+2*k)}
            else:
                presses = {300+40*k: 2-col for k in range(15)}
                presses.update({303+40*k+k%3: (1, 2, 3, 4, 21)[k//3] for k in range(15)})
            for j, item in enumerate(items):
                room, town = [log[j*SPAN:(j+1)*SPAN] for log in logs]
                total += rapid_pair(room, town, item, presses)
        print(f'R{run} {total} paired rapid notes')


def check_returns(rows, cap, visits):
    if len(rows) != visits+1:
        raise ValueError('Missing room returns')
    for i, row in enumerate(rows):
        if (row[:4] != (i, 127, 127, 7*i) or row[4].bit_count() != cap or row[5] != cap
                or row[6] < 98304 or row[7] < 384*1024 or not all(row[8:])):
            raise ValueError(f'Incomplete banks, releases or actors at visit {i}')
        if i > 1 and row[6:8] != rows[1][6:8]:
            raise ValueError('Heap opening changed across returns')


def check_pending(rows, cap, *, overlap, original_miss=False):
    if len(rows) != 4:
        raise ValueError('Missing pending-load transition')
    for i, row in enumerate(rows):
        ready = 127 if i == 3 else 0
        if (row[:4] != (i, ready, ready, i) or row[4].bit_count() != cap or row[5] != cap
                or row[6] < 98304 or row[7] < 384*1024 or not row[8]):
            raise ValueError(f'Failed to restore pending-load visit {i}')
        # Final visit queues all seven banks after three delayed requests.
        busy = i if overlap else 0
        missed = i if original_miss else 0
        accepted = i-missed+(7 if i == 3 else 0)
        door = ((1 << (i+1))-2) << 8 if overlap else 0
        if row[9:] != (i, busy, missed, busy-missed, accepted, 0, door):
            raise ValueError(f'Unexpected instrument worker history at visit {i}')


def returns(root):
    record = Struct('<16I')
    for run, cap, visits in ((1797, 32, 6), (1798, 16, 3)):
        for lab in 'ABCD':
            path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            check_returns(list(record.iter_unpack(path.read_bytes())), cap, visits)
        print(f'R{run} {4*visits} returns at {cap} pieces')
    for run in (1800, 1801, 1802, 1803):
        for lab in 'ABCD':
            path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            check_pending(list(record.iter_unpack(path.read_bytes())), 32 if run in (1800, 1803) else 16,
                          overlap=run != 1800, original_miss=run == 1801 and lab in 'AC')
        print(f'R{run} 12 delayed loads, room returns and subsequent registrations checked')


def main(root):
    returns(root)
    with (ROOT/'docs/instruments.csv').open() as source:
        items = [int(row['item'], 16) for row in csv.DictReader(source)]
    rapid(root, items)
    before = inspect(root, 1791, items+[items[0]], [(62.61, 28.8)]*2)
    after = inspect(root, 1794, RETEST, [(62.60, 28.94), (62.73, 28.63)])
    final = inspect(root, 1799, RETEST, [(62.61, 28.8)]*2)
    for item in items:
        if item in BANKS and before[item][0][0] >= .1:
            raise ValueError(f'{item:04X} expected original missing sample')
        for score, control in after.get(item, before[item])+final.get(item, []):
            if score < .16 or score-control < .1:
                raise ValueError(f'{item:04X} insufficient note evidence')
    print('35 models with matching notes, including all seven bank corrections')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    main(parser.parse_args().root)
