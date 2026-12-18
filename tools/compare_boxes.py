"""Validate native music box playback and tap timing in isolated EUR WA trials."""
import argparse
from pathlib import Path

from compare_eject import read

FIRST = 0x21e4
COUNT = 91
PHASES = ((630, 1), (646, 2), (677, 3), (886, 4), (917, 5), (1126, 6),
          (1157, 7), (1366, 4), (1397, 5))


def playback(rows, item):
    if (rows[330][2] != item or rows[1640][2] != 0x7ffe or rows[1641][2] != item
            or rows[-1][2] != item or rows[-1][14] != 6):
        raise ValueError('Music box Display or pickup failed')
    handle = rows[677][5]
    if not handle:
        raise ValueError('Missing music box voice')
    for t in range(630, 1640):
        r = rows[t]
        phase = next(p for start, p in reversed(PHASES) if start <= t)
        playing = 0 if t < 677 else 2 if phase in (3, 7) else 3
        frame = max(0, min(209, t-677)) + max(0, min(209, t-1157))
        if (r[0] != item or r[2] != 0x7ffe or r[13] != 2 or r[8] != phase
                or r[4] != playing or r[10] != frame or r[5] != (handle if playing else 0)
                or r[9] != (item-FIRST if playing else 0xffffffff)):
            raise ValueError(f'Wrong song, lid phase or playback position at {t}')


def paired(room, town, item):
    for rows in (room, town):
        playback(rows, item)
    for t in range(630, 1800):
        a, b = room[t], town[t]
        if (a[:5] != b[:5] or a[6:14] != b[6:14] or a[15] != b[15]
                or (196 if a[14] in (98, 67) else a[14]) != b[14]):
            raise ValueError(f'Player or actor mismatch at {t}')


def audio(folder, run, house, town, other):
    from compare_pcm import RATE, align, correlation, read as pcm
    import numpy as np

    def recording(key):
        return pcm(folder / f'a{run}{key}.pcm')

    room = recording(house)
    for tick in (695, 1175):
        i = round((91.8 + tick*.03343)*RATE)
        j = round((62 + tick*.03343)*RATE)
        ref = room[i:i+4*RATE]
        results = []
        for key in (town, other):
            clip = recording(key)[j:j+6*RATE]
            if len(clip) != 6*RATE or len(ref) != 4*RATE:
                raise ValueError('Incomplete recording')
            lag = align(ref[:RATE], clip[:3*RATE])
            results.append(correlation(ref[RATE:], clip[lag+RATE:lag+4*RATE]))
        score, control = results
        print(f'{house}/{town} {tick} L/R {score.round(3)}, other song {control.round(3)}')
        if np.any(score < .25) or np.any(score-control < .20):
            raise ValueError('Unconfirmed song identity')


def cluster(rows):
    seen = set()
    for r in rows:
        active, t, audio_count, faded, ready, other, drawn, shared = r[:8]
        if faded or other or shared or active != r[10].bit_count() or active > 12:
            raise ValueError(f'Invalid actor binding at {t}')
        if 350 <= t < 1800 or t >= 2500:
            if (active, audio_count, ready, drawn) != (12, 12, 12, 12):
                raise ValueError(f'Incomplete cluster at {t}')
        elif 2000 <= t < 2140 and active:
            raise ValueError('Cluster did not stream out')
        if not 360 <= t < 1800:
            continue
        dt = (t-360) % 120
        song = r[8]-FIRST
        if not 0 <= song < COUNT:
            raise ValueError(f'Unexpected box at {t}')
        if dt == 0:
            seen.add(song)
        phase = 2 if dt < 31 else 3 if dt < 70 else 4 if dt < 101 else 5
        if (r[9] != phase or r[12] != (0 if dt < 31 else 2 if dt < 70 else 3)
                or r[13] != (0xffffffff if dt < 31 else song)
                or bool(r[14]) != (dt >= 31) or r[15] != min(39, max(0, dt-31))):
            raise ValueError(f'Wrong box voice, phase or song at {t}')
    if len(seen) != 12:
        raise ValueError('Missing unique box')
    return seen


def restart(rows, item):
    if rows[4041][2] != item or rows[-1][2] != item:
        raise ValueError('Failed pickup after replay')
    for t in range(630, 4040):
        row = rows[t]
        phase = (1 if t < 646 else 2 if t < 677 else 3 if t < 3438 else
                 0 if t < 3469 else 1 if t < 3686 else 2 if t < 3717 else 3)
        playing = phase == 3
        frame = t - (677 if t < 3438 else 3717) if playing else 0
        if (row[0] != item or row[2] != 0x7ffe or row[8] != phase
                or row[4] != 2*playing or bool(row[5]) != playing or row[10] != frame
                or row[9] != (item-FIRST if playing else 0xffffffff)):
            raise ValueError(f'Wrong wind-down or restart at {t}')


def stage(rows):
    for i, r in enumerate(rows):
        if (r[:7] != (32, i, 32, 0, COUNT, 11, 102) or not r[7]
                or r[8] != i or r[10] != 0xffffffff):
            raise ValueError(f'Incomplete reload on town entry {i+1}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--audio', type=Path, help='Private a968A.pcm through a968D.pcm folder')
    args = parser.parse_args()
    folders = dict(zip('ABCD', args.profiles))
    seen = set()
    for directory in args.profiles:
        for run in (972, 973):
            seen.update(cluster(read(directory / f'Pa{run}.bin', 2740)))
        stage(read(directory / 'Pa974.bin', 7))
    if len(seen) != COUNT:
        raise ValueError('Incomplete song coverage')
    for house, town, other, song, long_song in (('A', 'C', 'D', 90, 87), ('B', 'D', 'C', 0, 3)):
        paired(*(read(folders[key] / 'Pa968.bin', 1800) for key in (house, town)), FIRST+song)
        if args.audio:
            audio(args.audio, 968, house, town, other)
        for key in (house, town):
            restart(read(folders[key] / 'Pa975.bin', 4200), FIRST+long_song)
    print('91 song starts, 28 stage entries and two paired pause and restart tests passed')


if __name__ == '__main__':
    main()
