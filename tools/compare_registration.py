"""Verify successful stereo registration and the first accepted B press."""
import argparse
from pathlib import Path

from compare_record_frames import frames
from compare_turn_pickup import read


def playback(house, town, start, end):
    for t in range(start, end):
        h, a = house[t], town[t]
        if any(h[k] != a[k] for k in (0, 2, 4, 6, 8, 10, 11, 12, 13, 15)):
            raise ValueError(f'Item, clip, controls, library or playback at {t}')
        if (bool(h[14]) != bool(a[14]) or
                (196 if h[7] in (67, 98) else h[7]) != a[7]):
            raise ValueError(f'Handle or action at {t}')


def registration(dirs, run, playing, indoor=None):
    versions = (indoor or run, run)
    logs = [read(d/f'Pa{v}.bin', 1900) for d, v in zip(dirs, versions)]
    playback(*logs, 530, 1890)
    if indoor is not None:
        for t in range(530, 1890):
            if logs[0][t][3] != logs[1][t][3]:
                raise ValueError(f'Stereo phase at {t}')
    for town, (folder, rows) in enumerate(zip(dirs, logs)):
        item = 0x2c4a if playing else 0x2a95
        if (rows[530][0] != item or rows[1255][2] != 0x212c or rows[1256][2] != 0x7ffe
                or rows[1255][10] != 9 or rows[1256][10] != 11
                or rows[1255][13] != (3 if playing else 0xffffffff)
                or rows[1257][13] != 1 or rows[1674][2] != item or rows[-1][2] != 0x29f0):
            raise ValueError('Transfer or selection failed')
        ready = 1278 if playing else 1273
        if rows[ready-1][6] == 7 or rows[ready][6] != 7 or not rows[ready][14]:
            raise ValueError('Playback onset')
        images = frames(folder/f'View{versions[town]}.raw', town)
        for begin, end, step, opening in ((850, 870, 858, False), (1254, 1280, 1262, True),
                                          (1580, 1600, 1587, False)):
            for t in range(begin, end):
                age = t-step if opening else step+2-t
                y = None if age < 0 else (197, 111, 39, 9)[min(age, 3)]
                if images.get(t) != (y, int(town and y is not None)):
                    raise ValueError(f'{folder} header at {t}')
    print(f'{item:04X} transfer, playback, slide and pickup passed')


def sweep(dirs, run, column):
    house, town = [read(d/f'Pa{run}.bin', 6060) for d in dirs]
    for i in range(6):
        delay = 30+4*i+column
        start = 540+920*i
        close = 460+delay if delay >= 43 else 715
        playback(house, town, start, start+820)
        for outside, log in enumerate((house, town)):
            r = log[start:start+820]
            if (r[485][2] != 0x212f+i or r[486][2] != 0x7ffe or r[487][13] != 4+i
                    or r[486][10] != (9 | (((1 << (i+1))-1) << 4))
                    or r[460+delay][15] != 2 or r[600][6] != 7):
                raise ValueError(f'Transfer, playback or B at delay {delay}')
            release = close+23+outside
            if r[release-1][5] != (768 if outside else 98) or r[release][5]:
                raise ValueError(f'Close at delay {delay}')
    print(f'Column {column} passed six registration delays')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs='+', help='A B C D and optionally U V Y Z')
    parser.add_argument('--run', type=int, required=True)
    parser.add_argument('--delays', action='store_true')
    parser.add_argument('--indoor', type=int, help='Indoor reference for a later outdoor frame run')
    args = parser.parse_args()
    if len(args.profiles) != (8 if args.delays else 4):
        parser.error('Expected four profiles for frames or eight for delays')
    for j in range(0, len(args.profiles), 2):
        if args.delays:
            sweep(args.profiles[j:j+2], args.run, j//2)
        else:
            registration(args.profiles[j:j+2], args.run, j//2, args.indoor)
