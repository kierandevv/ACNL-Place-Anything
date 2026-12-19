"""Check isolated large slide recordings and their private EUR WA movement traces."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np

from compare_pcm import RATE, isolated_ranges, read as pcm
from compare_special_moves import CUES, EXPECTED, compare_motion, verify
from compare_turn_pickup import read

BIG = 0x1000964
CABINET = 0x2f58
LARGE = set(CUES[BIG]) | {0x3040}


def seconds(row):
    return ((row[2] << 32) + row[14]) / 268123480


def compare_wave(room, town, frames):
    if room.shape != (frames, 2) or town.shape != room.shape:
        raise ValueError('Wrong sound length')
    if not np.all(np.max(np.abs(room.astype(float)), axis=0) > 100):
        raise ValueError('Quiet reference')
    diff = room.astype(float) - town
    peak = int(np.max(np.abs(diff)))
    rms = float(np.sqrt(np.mean(diff**2)))
    if peak > 50 or rms > 2:
        raise ValueError(f'Slide waveform mismatch {peak} / {rms:.3f}')
    return peak, rms


def trace(root, run, lab):
    return read(root / f'voice2460{lab}/user/sdmc/Vapecord/Pa{run}.bin', 1200)


def check_controls(root, pairs):
    # Baseline outdoor handles fired even though only the cabinet reached PCM.
    for lab in 'CDYZ':
        rows = trace(root, 2460, lab)
        for t in (0, 600):
            verify(rows[t:t+600], rows[t][0])
        sound = pcm(root / f'voice2460{lab}.pcm')
        if len(sound) < RATE*120:
            raise ValueError('Incomplete baseline recording')
        if lab == 'C':
            plays = isolated_ranges(sound, 2)
            if rows[600][0] != CABINET or any(s.stop-s.start != 25810 for s in plays):
                raise ValueError('Missing baseline cabinet control')
        elif np.any(sound[15*RATE:]):
            raise ValueError('Unexpected baseline audio')

    seen = set()
    for run in (2463, 2464):
        for pair in pairs:
            a, b = [trace(root, run, lab) for lab in pair]
            for t in (0, 600):
                x, y = a[t:t+600], b[t:t+600]
                item = x[0][0]
                cue = BIG if item in LARGE else EXPECTED.get(item, 0x10007d8)
                verify(x, item, cue)
                verify(y, item, cue)
                compare_motion(x, y, item, cue)
                seen.add(item)
    if seen | LARGE != set(range(0x302e, 0x3042)) | {0x2f48, 0x2fc9, 0x2fd9, 0x2fda, 0x307e, 0x3098}:
        raise ValueError('Missing large model')


def capture(root, run, lab):
    rows = trace(root, run, lab)
    sound = pcm(root / f'voice{run}{lab}.pcm')
    plays = isolated_ranges(sound, 4)
    for k in (0, 1):
        start = 600*k
        part = rows[start:start+600]
        item = part[0][0]
        verify(part, item, BIG if item in LARGE else EXPECTED[item])
        a, b = plays[2*k:2*k+2]
        spacing = seconds(part[419])-seconds(part[354])
        if abs((b.start-a.start)/RATE-spacing) > 0.05:
            raise ValueError(f'{item:04X} recording out of sync')
        yield part, sound[a], sound[b]


def compare(root):
    seen = set()
    pairs = ('AC', 'BD', 'UY', 'VZ')
    check_controls(root, pairs)
    for run in (2465, 2466, 2467):
        for pair in (('BD',) if run == 2467 else pairs):
            for room, town in zip(*(capture(root, run, lab) for lab in pair)):
                item = room[0][0][0]
                if town[0][0][0] != item:
                    raise ValueError('Wrong paired item')
                if run == 2466 and item == 0x3038:
                    if room[0][466][3] != 28 or seconds(room[0][466])-seconds(room[0][465]) < 1:
                        raise ValueError('Expected indoor interruption after release')
                else:
                    compare_motion(room[0], town[0], item, BIG if item in LARGE else EXPECTED[item])
                    seen.add(item)
                for i, move in enumerate(('push', 'pull'), 1):
                    peak, rms = compare_wave(room[i], town[i], 25810 if item == CABINET else 35199)
                    yield [run, pair, f'{item:04X}', move, len(room[i]), peak, f'{rms:.4f}']
    if seen != LARGE | {CABINET}:
        raise ValueError('Incomplete movement sample')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    result = list(compare(parser.parse_args().root))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('run', 'pair', 'item', 'move', 'frames', 'peak_error', 'rms_error'))
    writer.writerows(result)
