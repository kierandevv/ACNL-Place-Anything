"""Verify isolated large slides with competing banks across EUR WA house returns."""
import argparse
import csv
from pathlib import Path
import struct
import sys

import numpy as np

from compare_pcm import RATE, isolated_ranges, read as pcm
from compare_receiver_audio import match
from compare_slide_audio import capture, compare_wave, seconds
from compare_special_moves import compare_motion, verify
from compare_turn_pickup import read

CHECKS = (0, 150, 255, 310, 325, 350, 460, 580)
MODES = dict(C=3, D=4, Y=7, Z=8)


def banks(rows, lab, visit, silent):
    releases = visit * (7 if silent else 8)
    if tuple(r[1] for r in rows) != CHECKS:
        raise ValueError('Missing bank snapshot')
    for row in rows:
        index, tick, mode, queue, ready, valid, stage, structure, freed, denied, space, spare, a, b, job, archive = row
        if (index != visit or mode != MODES[lab] or freed != releases or not archive
                or not space or not spare or stage & structure or stage | structure != ready
                or ready != valid or (stage if lab != 'D' else structure)):
            raise ValueError(f'Invalid bank ownership or releases at {lab}/{visit}/{tick}')
        pressure = lab in 'YZ' and 100 <= tick < (330 if lab == 'Y' else 275)
        if a or bool(b) != pressure or (pressure and spare >= 384*1024+4096+19520):
            raise ValueError('Wrong temporary pressure')
        if denied != (128 if lab in 'YZ' and (visit or tick) else 0):
            raise ValueError('Unexpected allocation refusal')
        if tick == 0:
            expected = 0
        elif lab == 'D' and tick == 150:
            expected = 128
        elif silent or pressure or (lab == 'Z' and tick == 310):
            expected = 127
        else:
            expected = 255
        if ready != expected or queue or job:
            raise ValueError(f'Bank schedule at {lab}/{visit}/{tick} mask {ready}')
    return rows[-1][6:12]


def mixed_scores(sound, moves, reference):
    origin = seconds(moves[354])
    anchor = None
    for j in range(4):
        result = []
        for t, ref in zip((354, 419), reference[1:]):
            delta = seconds(moves[j*600+t])-origin
            # The pull uses nearly the same sample. Exclude it from the first push window.
            centre = 74.5 if anchor is None else anchor+delta
            score, at = match(ref, sound, centre, 1 if anchor is None else .08, 1)
            if anchor is None:
                anchor = at
            control, _ = match(ref, sound, at-4, .08, 1)
            if score < .2 or score-control < .15:
                raise ValueError(f'Inconclusive mixed slide {j}/{t} {score} vs {control}')
            result.extend([round(score, 4), round(control, 4)])
        yield result


def check(root, run, lab, reference):
    folder = root / f'voice2460{lab}/user/sdmc/Vapecord'
    rows = list(struct.iter_unpack('<16I', (folder/f'Bank{run}.bin').read_bytes()))
    if len(rows) != 32:
        raise ValueError('Incomplete house route')
    moves = read(folder/f'Pa{run}.bin', 2400)
    sound = pcm(root/f'voice{run}{lab}.pcm')
    silent = run == 2469 and lab == 'Y'
    if run == 2471:
        mixed = mixed_scores(sound, moves, reference)
    elif silent:
        if len(sound) < 180*RATE or np.any(sound[15*RATE:]):
            raise ValueError('Expected the silent control')
    else:
        plays = isolated_ranges(sound, 8)
    for visit in range(4):
        state = banks(rows[8*visit:8*visit+8], lab, visit, silent)
        if visit == 1:
            openings = state[-2:]
        if visit > 1 and state[-2:] != openings:
            raise ValueError('Heap openings changed after first return')
        move = moves[600*visit:600*visit+600]
        verify(move, 0x3037)
        compare_motion(reference[0], move, 0x3037)
        result = ['', '', '', '']
        if run == 2471:
            result.extend(next(mixed))
        elif not silent:
            a, b = plays[2*visit:2*visit+2]
            if abs((b.start-a.start)/RATE-(seconds(move[419])-seconds(move[354]))) > .05:
                raise ValueError('Recording out of sync')
            result = []
            for ref, play in zip(reference[1:], (a, b)):
                peak, rms = compare_wave(ref, sound[play], 35199)
                result.extend([peak, f'{rms:.4f}'])
        if run != 2471:
            result.extend(['']*4)
        yield [run, lab, visit, *state, 0 if silent else 2, *result]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    reference = next(capture(root, 2466, 'A'))
    results = [row for run in (2469, 2470, 2471) for lab in MODES for row in check(root, run, lab, reference)]
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('run', 'profile', 'visit', 'stage_mask', 'structure_mask', 'releases', 'refused_mask',
                     'stage_free', 'structure_free', 'sounds', 'push_peak', 'push_rms', 'pull_peak', 'pull_rms',
                     'push_score', 'push_control', 'pull_score', 'pull_control'))
    writer.writerows(results)
