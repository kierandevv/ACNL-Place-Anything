"""Compare timed quarter turns and isolated stereo sound on EUR WA Azahar."""
import argparse
import csv
from pathlib import Path
import sys

from compare_receiver_audio import match
from compare_pcm import RATE, isolated_ranges, read as pcm
from compare_turn_pickup import read
from compare_slide_audio import compare_wave, seconds
from compare_special_moves import compare_motion
from compare_wheels import TURN

LARGE = set(range(0x302e, 0x3042)) | {0x2f48, 0x2fc9, 0x2fd9, 0x2fda, 0x307e, 0x3098}
CONTROLS = {0x2b32, 0x2b38, 0x2b3b, 0x2cec, 0x2ed4, 0x2b10}
DOUBLES = (0x2a5f, 0x2c44, 0x2ab7, 0x2b45)


def verify(rows, item, *, blocked=False, reverse=False):
    if len(rows) != 600 or any(r[0] != item or r[5] != int(i < 138 or i >= 521)
                               for i, r in enumerate(rows)):
        raise ValueError(f'{item:04X} pocket transfer')
    starts = []
    clips = (164, 165) if reverse else (165, 164)
    for t in range(300, 500):
        row = rows[t]
        buttons = int(320 <= t < 465)
        if 347 <= t < 359 or 412 <= t < 424:
            buttons |= 0x20000000 if (t < 400) != reverse else 0x10000000
        if row[15] != buttons:
            raise ValueError(f'{item:04X} unexpected stick or grip at {t}')
        if row[13] != (3 if (not blocked and 348 <= t < 363) or 413 <= t < 428 else 2):
            raise ValueError(f'{item:04X} turn phase at {t}')
        if blocked and 348 <= t < 373 and row[3] != 159:
            raise ValueError('Rejected turn left the grip pose')
        for start, clip in zip((349, 414), clips):
            if blocked and start == 349:
                continue
            if start <= t < start+24 and row[3] != clip:
                raise ValueError(f'{item:04X} turn clip at {t}')
        if 0x1000965 in row[6:9]:
            raise ValueError(f'{item:04X} unexpected half-turn sound')
        count = row[6:9].count(TURN) - rows[t-1][6:9].count(TURN)
        if count > 0:
            starts.extend([t]*count)
    if starts != ([413] if blocked else [348, 413]):
        raise ValueError(f'{item:04X} turn cues {starts}')
    angles = [0, 0, 0x4000] if blocked else [0, 0x4000 if reverse else 0xc000, 0]
    if [rows[t][12] for t in (340, 400, 480)] != angles:
        raise ValueError(f'{item:04X} incorrect quarter turn')
    if rows[521][13] != 6 or rows[550][9]:
        raise ValueError(f'{item:04X} pickup failed')


def capture(root, run, lab, count):
    rows = read(root/f'voice2460{lab}/user/sdmc/Vapecord/Pa{run}.bin', count*600)
    sound = pcm(root/f'voice{run}{lab}.pcm')
    ticks = []
    for start in range(0, len(rows), 600):
        item = rows[start][0]
        blocked = run == 2475 and item in DOUBLES
        verify(rows[start:start+600], item, blocked=blocked, reverse=run == 2476)
        if not blocked:
            ticks.append(start+348)
        ticks.append(start+413)
    plays = isolated_ranges(sound, len(ticks))
    offsets = [play.start/RATE - seconds(rows[t]) for play, t in zip(plays, ticks)]
    if max(offsets)-min(offsets) > .05:
        raise ValueError(f'Audio timing drift {run}{lab}')
    return rows, dict(zip(ticks, (sound[p] for p in plays)))


def compare(root):
    seen = set()
    for run, count in ((2474, 8), (2475, 2), (2476, 1)):
        for pair in ('AC', 'BD', 'UY', 'VZ'):
            (a, x), (b, y) = [capture(root, run, lab, count) for lab in pair]
            for i in range(count):
                start = 600*i
                room, town = (rows[start:start+600] for rows in (a, b))
                item = room[0][0]
                if item != town[0][0]:
                    raise ValueError('Item mismatch')
                if run == 2474 and item == 0x2f48:
                    if room[466][3] != 28 or seconds(room[466])-seconds(room[465]) < 5:
                        raise ValueError('Expected the indoor interruption after both turns')
                    if any(r[3:5] != s[3:5] or r[12:14] != s[12:14]
                           for r, s in zip(room[320:466], town[320:466])):
                        raise ValueError('Motion differs before indoor interruption')
                else:
                    compare_motion(room, town, item, TURN)
                    if (run, item) in seen:
                        raise ValueError(f'Duplicate trial for {item:04X}')
                    seen.add((run, item))
                directions = ('right', 'left') if run == 2476 else ('left', 'right')
                for offset, direction in zip((348, 413), directions):
                    tick = start+offset
                    if tick not in x:
                        yield run, pair, f'{item:04X}', direction, 0, '', ''
                        continue
                    frames = len(x[tick])
                    if frames not in (14206, 14207, 14208):
                        raise ValueError(f'{item:04X} unexpected indoor duration')
                    peak, rms = compare_wave(x[tick], y[tick], frames)
                    yield run, pair, f'{item:04X}', direction, frames, peak, f'{rms:.4f}'
    expected = {2474: (LARGE | CONTROLS) - {0x2f48},
                2475: {*DOUBLES, 0x2f48, 0x2b08, 0x2c1a, 0x2e58}, 2476: DOUBLES}
    if seen != {(run, item) for run, items in expected.items() for item in items}:
        raise ValueError('Missing uninterrupted rotation trial')


def floor_mix(root):
    for pair in ('AC', 'BD', 'UY', 'VZ'):
        room, cues = capture(root, 2474, pair[0], 8)
        lab = pair[1]
        guide, _ = capture(root, 2474, lab, 8)
        rows = read(root/f'voice2460{lab}/user/sdmc/Vapecord/Pa2481.bin', 4800)
        sound = pcm(root/f'voice2481{lab}.pcm')
        anchor = None
        for t in range(0, 4800, 600):
            item = room[t][0]
            verify(rows[t:t+600], item)
            compare_motion(guide[t:t+600], rows[t:t+600], item, 0x10007da)
            for k in (348, 413):
                tick = t+k
                ref = cues[tick]
                delta = seconds(rows[tick])-seconds(rows[348])
                centre = 74.4 if anchor is None else anchor+delta
                score, at = match(ref, sound, centre, 1 if anchor is None else .08, 1)
                if anchor is None:
                    anchor = at
                control, _ = match(ref, sound, at-4, .08, 1)
                if score < .2 or score-control < .15:
                    raise ValueError(f'Inconclusive mixed turn {pair}/{tick}')
                yield pair, f'{item:04X}', tick, round(score, 4), round(control, 4)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--mix', action='store_true', help='Compare the R2481 outdoor mix')
    args = parser.parse_args()
    results = list(floor_mix(args.root) if args.mix else compare(args.root))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('pair', 'item', 'tick', 'score', 'control') if args.mix else
                    ('run', 'pair', 'item', 'stick', 'frames', 'peak_error', 'rms_error'))
    writer.writerows(results)
