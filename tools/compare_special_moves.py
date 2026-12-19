"""Compare the special movement cues of 44 models in private EUR WA traces."""
import argparse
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


def verify(rows, item):
    if len(rows) != 600 or any(r[0] != item or r[5] != int(i < 138 or i >= 521) for i, r in enumerate(rows)):
        raise ValueError(f'{item:04X} wrong item or pocket transfer')
    starts = []
    for i in range(300, 500):
        r = rows[i]
        state = 4 if 354 <= i < 377 else 5 if 419 <= i < 442 else 2
        if r[13] != state or not r[9]:
            raise ValueError(f'{item:04X} movement failed at {i}')
        # Continuous effects can own the first handle. Count across all three.
        before = rows[i-1][6:9].count(EXPECTED[item])
        now = r[6:9].count(EXPECTED[item])
        if now > before:
            starts.extend([i]*(now-before))
    if starts != [354, 419]:
        raise ValueError(f'{item:04X} cue starts {starts}')
    z = value(rows[300][11])
    if value(rows[400][11]) != z-32 or value(rows[480][11]) != z:
        raise ValueError(f'{item:04X} incorrect travel')
    if rows[521][13] != 6 or rows[550][9]:
        raise ValueError(f'{item:04X} pickup did not finish')


def compare(root):
    seen = set()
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
                for i in range(300, 465):
                    if room[i][3:5] != town[i][3:5] or room[i][12:14] != town[i][12:14]:
                        raise ValueError(f'{item:04X} grip or actor mismatch at {i}')
                    for j in (10, 11):
                        delta = value(room[i][j])-value(room[300][j])
                        if abs(delta-(value(town[i][j])-value(town[300][j]))) > 0.0001:
                            raise ValueError(f'{item:04X} trajectory mismatch at {i}')
                seen.add(item)
    if seen != set(EXPECTED):
        raise ValueError('Missing special movement trial')
    print(f'{len(seen)} indoor and outdoor pairs, {2*len(seen)} matching movement starts')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
