"""Measure the rendered selector header in private EUR WA RGB565 captures."""
import argparse
from pathlib import Path
from struct import Struct

import numpy as np

from compare_turn_pickup import read

META = Struct('<4I')
FRAME = META.size + 512*320


def header(pixels, town):
    # The indoor framebuffer can start mid-column. Locate the 16 rows
    # of padding from the unused portion of the 256-pixel stride.
    black = np.flatnonzero((pixels == 0).sum(axis=0) > 270)
    if len(black) == 16:
        pixels = np.roll(pixels, 240-int(black[0]), axis=1)
    rgb = pixels[:, :240].T[::-1]
    if town:
        # Disabled Shuffle for two tracks, then enabled after registration.
        mask = ((rgb == ((18 << 11) | (40 << 5) | 18))
                | (rgb == ((2 << 11) | (22 << 5) | 11)))
    else:
        mask = ((rgb >> 11) < 10) & ((rgb & 31) >= 9) & (((rgb >> 5) & 63) < 35)
    lines = np.flatnonzero(mask.sum(axis=1) > 125)
    return int(lines[0]) if len(lines) else None


def frames(path, town):
    raw = path.read_bytes()
    if not raw or len(raw) % FRAME:
        raise ValueError(f'Incomplete capture in {path}')
    result = {}
    for pos in range(0, len(raw), FRAME):
        t, stride, bpp, drawn = META.unpack_from(raw, pos)
        if (stride, bpp) != (512, 2) or drawn > int(town):
            raise ValueError(f'Invalid header at {t}')
        pixels = np.frombuffer(raw, '<u2', 320*256, pos+META.size).reshape(320, 256)
        sample = (header(pixels, town), drawn)
        if result.setdefault(t, sample) != sample:
            raise ValueError(f'Conflicting draws at {t}')
    return result

def check_pair(home, town, version, column, controls=False, stream=False):
    expected_item = (0x2a95, 0x2c4a, 0x2c4b, 0x2c4c)[column]
    undo = column == 2
    last = 1030 if undo else 760
    for outside, directory in enumerate((home, town)):
        run = 1563 if stream and not outside else version
        captures = frames(directory/f'View{run}.raw', outside)
        extra = 800 if stream and outside else 0
        rows = read(directory/f'Pa{run}.bin', 1340+extra)
        if extra:
            if (any(r[9] or r[13] for r in rows[720:920]) or
                    any(not r[9] or not r[13] or r[12] != 2 for r in rows[1300:1320])):
                raise ValueError('Missing departure or incomplete restoration')
            rows = rows[:520]+rows[1320:]
        if (rows[520][0] != expected_item or rows[520][2] != 0x7ffe
                or rows[1154][2] != expected_item or rows[-1][2] != 0x29f0
                or any(row[6] for row in rows[530:1100])):
            raise ValueError(f'{directory} missing item, pickup or unintended playback')
        if controls:
            contacts = ((), ((735, 740, 160, 212),),
                        ((640, 645, 250, 170), (837, 873, 160, 73)),
                        ((558, 618, 160, 73),))[column]
            for t in range(530, 1100):
                touch = next((x | (y << 16) for begin, end, x, y in contacts
                              if begin <= t < end), 0)
                back = (810, 1010) if undo else () if column == 1 else (740,)
                held = 1 if 540 <= t < 545 else 2 if any(b <= t < b+4 for b in back) else 0
                if rows[t][8] != touch or rows[t][15] != held:
                    raise ValueError(f'{directory} unexpected controls at {t}')
        if undo and any(row[2] != 0x212c for row in rows[530:1080]):
            raise ValueError('Cancel changed the test record')
        for t in range(540, 570):
            expected = 0 if t < 546 else (256 if t < 566 else 768)
            if not outside:
                expected = 98 if t >= 549 else 0
            if rows[t][5] != expected or rows[t][15] != int(t < 545):
                raise ValueError(f'Incorrect entry at {t}')
        for t in range(last-6, last+10):
            expected = 768 if outside else 98
            if rows[t][5] != (expected if t < last+3+outside else 0):
                raise ValueError(f'Incorrect menu release at {t}')
        windows = [(550, 566, 555, True), (last-9, last+9, last-3, False)]
        if undo:
            windows.extend(((650, 668, 658, False), (830, 850, 837, True)))
        for begin, end, start, entering in windows:
            for t in range(begin, end):
                step = t-start if entering else start+2-t
                y = None if step < 0 else (197, 111, 39, 9)[min(step, 3)]
                expected = (y, int(outside and y is not None))
                if captures.get(t) != expected:
                    raise ValueError(f'{directory} at {t}: {captures.get(t)}, expected {expected}')
        if undo and outside:
            for t in range(725, 800):
                if rows[t][5] != 267 or captures[t][1]:
                    raise ValueError(f'Pocket picker covered at {t}')
    print(f'{expected_item:04X} header movement, input timing and pickups passed')



def check_delays(home, town, version, column):
    house, outside = (read(folder/f'Pa{version}.bin', 4280) for folder in (home, town))
    for i in range(6):
        delay = 18+4*i+column
        start = 540+600*i
        close = 270+delay if delay >= 38 else 470
        for t in range(550):
            h, a = house[start+t], outside[start+t]
            held = 1 if t < 5 else 2 if 270 <= t < 274 or t == 270+delay or 470 <= t < 474 else 0
            if (h[15] != held or a[15] != held or h[2] != 0x212c or a[2] != 0x212c
                    or h[6] or a[6] or not all((h[9], a[9], h[13], a[13]))):
                raise ValueError(f'Input, playback or ownership at delay {delay} +{t}')
            if h[4] != a[4] or (196 if h[7] == 98 else h[7]) != a[7]:
                raise ValueError(f'Player mismatch at delay {delay} +{t}')
            if (h[5] != (98 if 9 <= t < close+23 else 0)
                    or (106 <= t < 291 and a[5] != 267)
                    or (308 <= t < close+24 and a[5] != 768)
                    or (t >= close+24 and a[5])):
                raise ValueError(f'Menu timing at delay {delay} +{t}')
    print(f'Column {column} passed six cancellation delays')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--run', type=int, required=True)
    parser.add_argument('--delays', action='store_true', help='Test repeated B after canceling Add')
    parser.add_argument('--controls', action='store_true', help='Check recorded touches in R1563')
    parser.add_argument('--stream', action='store_true', help='Compare against R1563 indoor controls')
    args = parser.parse_args()
    for col in range(4):
        pair = args.profiles[2*col:2*col+2]
        if args.delays:
            check_delays(*pair, args.run, col)
        else:
            check_pair(*pair, args.run, col, args.controls or args.stream, args.stream)
