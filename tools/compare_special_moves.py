"""Compare the special movement cues of 44 models in private EUR WA traces."""
import argparse
import csv
from math import isclose
from pathlib import Path

from compare_drag import value
from compare_turn_pickup import read

CUES = {
    0x10008a4: (0x2b64, 0x2b6c, 0x2b6f, 0x2b76, 0x2b77, 0x2b78, 0x2cc0, 0x2d3e,
                0x2efb, 0x2f53, 0x2f66, 0x2fc0, 0x2fc8, 0x2fe7),
    0x10008a5: (0x2acd, 0x2d44, 0x2d4a, 0x2dee, 0x2f1d, 0x2f62),
    0x10008a6: (0x2f4d, 0x2fa8, 0x302a, 0x2f58),
    0x10008a7: (0x2b07, 0x2b08, 0x2b0c, 0x2b0f, 0x2b10, 0x3030, 0x3034),
    0x1000964: (0x302f, 0x3032, 0x3033, 0x3035, 0x3036, 0x3037, 0x3038, 0x3039,
                0x303a, 0x303b, 0x303d, 0x303e),
    0x1000876: (0x2b32,),
}
EXPECTED = {item: cue for cue, items in CUES.items() for item in items}
REPEAT = {0x3030, 0x3033, 0x3034, 0x3035}


def verify(rows, item, cue=None, *, pull_cue=None, axis=11, step=-32):
    if cue is None:
        cue = EXPECTED[item]
    if pull_cue is None:
        pull_cue = cue
    if len(rows) != 600 or any(r[0] != item or r[5] != int(i < 138 or i >= 521) for i, r in enumerate(rows)):
        raise ValueError(f'{item:04X} wrong item or pocket transfer')
    starts = []
    for i in range(300, 500):
        r = rows[i]
        state = 4 if 354 <= i < 377 else 5 if 419 <= i < 442 else 2
        if r[13] != state or not r[9]:
            raise ValueError(f'{item:04X} movement failed at {i}')
        # Continuous effects can own the first handle. Count across all three.
        for sound in {cue, pull_cue}:
            before = rows[i-1][6:9].count(sound)
            now = r[6:9].count(sound)
            if now > before:
                starts.extend([(i, sound)]*(now-before))
    if starts != [(354, cue), (419, pull_cue)]:
        raise ValueError(f'{item:04X} cue starts {starts}')
    origin = value(rows[300][axis])
    if value(rows[400][axis]) != origin+step or value(rows[480][axis]) != origin:
        raise ValueError(f'{item:04X} incorrect travel')
    if rows[521][13] != 6 or rows[550][9]:
        raise ValueError(f'{item:04X} pickup did not finish')


def compare_motion(room, town, item, movement=None, *, pull_cue=None):
    if movement is None:
        movement = EXPECTED[item]

    def companions(row):
        return sorted(cue for cue in row[6:9] if cue and cue not in (movement, pull_cue))

    for i in range(300, 600):
        a, b = room[i], town[i]
        if i < 520 and companions(a) != companions(b):
            raise ValueError(f'{item:04X} companion cue mismatch at {i}')
        if a[3:5] != b[3:5] or a[12:14] != b[12:14] or a[15] != b[15]:
            raise ValueError(f'{item:04X} grip, input or actor mismatch at {i}')
        for rows in (room, town):
            actor = rows[i][9]
            if (i < 528 and (not actor or actor != rows[300][9])) or (i >= 528 and actor):
                raise ValueError(f'{item:04X} actor continuity at {i}')
        if i < 528:
            for j in (10, 11):
                delta = value(a[j])-value(room[300][j])
                if not isclose(delta, value(b[j])-value(town[300][j]), rel_tol=0, abs_tol=0.0001):
                    raise ValueError(f'{item:04X} trajectory mismatch at {i}')


def handle_length(rows, item, start, stop):
    # Follow the cue across handle slots. A live handle does not prove audible output.
    for i in range(start, stop):
        if EXPECTED[item] not in rows[i][6:9]:
            if i == start:
                raise ValueError(f'{item:04X} missing cue at {start}')
            return i-start
    raise ValueError(f'{item:04X} unfinished cue at {stop}')


def compare(root, report=None):
    seen = set()
    durations = []
    for run, count in ((1721, 6600), (1722, 600)):
        for labs in ('AC', 'BD', 'UY', 'VZ'):
            a, b = [read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', count) for lab in labs]
            for t in range(0, count, 600):
                room, town = a[t:t+600], b[t:t+600]
                item = room[0][0]
                verify(town, item)
                if run == 1721 and item in REPEAT:
                    if item in (0x3030, 0x3033):
                        if room[467][3] != 28 or room[-1][5]:
                            raise ValueError('Expected interrupted indoor pickup')
                    elif room[300][9] or not room[300][5]:
                        raise ValueError('Expected stranded indoor item from previous trial')
                    continue
                if item in seen or (run == 1722 and item not in REPEAT):
                    raise ValueError('Unexpected repeat')
                verify(room, item)
                compare_motion(room, town, item)
                for move, start, stop in (('push', 354, 419), ('pull', 419, 520)):
                    inside, outside = [handle_length(rows, item, start, stop) for rows in (room, town)]
                    durations.append((f'{item:04X}', run, labs, move, inside, outside, outside-inside))
                seen.add(item)
    if seen != set(EXPECTED):
        raise ValueError('Missing special movement trial')
    print(f'{len(seen)} indoor and outdoor pairs, {2*len(seen)} matching movement starts')
    print(f'{sum(row[-1] != 0 for row in durations)} different handle lengths')
    if report:
        with report.open('w', newline='', encoding='ascii') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(('item', 'run', 'pair', 'move', 'room_updates', 'town_updates', 'delta'))
            writer.writerows(sorted(durations))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    compare(args.root, args.report)
