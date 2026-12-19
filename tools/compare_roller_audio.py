"""Check isolated roller, floating, motor and tape audio from private EUR WA runs."""
import argparse
import csv
from pathlib import Path
import sys

from compare_pcm import RATE, isolated_ranges, read as pcm
from compare_slide_audio import compare_wave, seconds
from compare_special_moves import EXPECTED, compare_motion, verify
from compare_turn_pickup import read
from compare_wheels import CUES as WHEELS, SLIDE, TAPE


ROLLERS = {item: cue for item, cue in EXPECTED.items() if 0x10008a4 <= cue <= 0x10008a7}
ROLLERS[0x2cec] = WHEELS[0x2cec]
LENGTHS = {
    0x10008a4: (31381, 31382), 0x10008a5: (32604,), 0x10008a6: (25810,),
    0x10008a7: (57188, 57189, 57190), 0x1000876: (61365,), 0x1000877: (21012,),
    0x1000878: (24026,), SLIDE: (21421,), TAPE: (19382,),
}


def capture(root, run, lab, count):
    rows = read(root/f'voice2460{lab}/user/sdmc/Vapecord/Pa{run}.bin', count*600)
    sound = pcm(root/f'voice{run}{lab}.pcm')
    # The motor can leave only 0.296 seconds of silence before the pull.
    plays = isolated_ranges(sound, count*2, gap=.2)
    offsets = []
    for i, play in enumerate(plays):
        tick = 600*(i//2) + (354 if i%2 == 0 else 419)
        offsets.append(play.start/RATE - seconds(rows[tick]))
    if max(offsets)-min(offsets) > .05:
        raise ValueError(f'Clock drift in {run}{lab}')
    return rows, [sound[play] for play in plays]


def compare(root):
    for run, count in ((2472, 8), (2473, 2)):
        seen = set()
        for pair in ('AC', 'BD', 'UY', 'VZ'):
            (a, x), (b, y) = [capture(root, run, lab, count) for lab in pair]
            for trial in range(count):
                start = 600*trial
                room, town = a[start:start+600], b[start:start+600]
                item = room[0][0]
                reverse = run == 2473 and trial == 1
                liner = item == 0x2ed4
                cue = (ROLLERS if run == 2472 else WHEELS)[item]
                push, pull = ((TAPE, SLIDE) if reverse else (SLIDE, TAPE)) if liner else (cue, cue)
                for rows in (room, town):
                    verify(rows, item, push, pull_cue=pull, axis=10 if liner else 11,
                           step=32 if reverse else -32)
                compare_motion(room, town, item, push, pull_cue=pull)
                seen.add((item, reverse))
                for j, sound in enumerate((push, pull)):
                    pos = 2*trial+j
                    length = len(x[pos])
                    if length not in LENGTHS[sound]:
                        raise ValueError(f'Unexpected indoor audio length for {item:04X}')
                    peak, rms = compare_wave(x[pos], y[pos], length)
                    yield (run, pair, f'{item:04X}', 'X' if liner else 'Z', 1 if reverse else -1,
                           'pull' if j else 'push', f'{sound:08X}', length, peak, f'{rms:.4f}')
        expected = ({(item, False) for item in ROLLERS} if run == 2472 else
                    {(item, end) for item in WHEELS if item != 0x2cec for end in (True, False)})
        if seen != expected:
            raise ValueError(f'Incomplete model coverage for {run}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    results = list(compare(parser.parse_args().root))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('run', 'pair', 'item', 'axis', 'push_direction', 'move', 'cue',
                     'frames', 'peak_error', 'rms_error'))
    writer.writerows(results)
