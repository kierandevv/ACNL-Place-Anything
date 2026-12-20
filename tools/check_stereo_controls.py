"""Compare EUR WA stereo list controls using isolated Azahar profiles."""
import argparse
from pathlib import Path

from check_stereo_menu import ITEMS, capture, marked_frames, point

BUTTONS = (('L', 512), ('Y', 2048), ('R', 256), ('Right', 16),
           ('Up', 64), ('Down', 128), ('Left', 32), ('A', 1))


def gesture(case, i, t):
    """Pad bits shifted left once. Bit zero is stylus contact."""
    if case in (1, 4, 5):
        gap = {1: (2, 4, 8, 12), 4: (3, 5, 6, 7), 5: (13, 16, 20, 23)}[case][i]
        return 256 if t in (520, 520+gap) else 128 if t in (620, 620+gap) else 0
    if case == 3 and i < 2:
        if 590 <= t < 612:
            return 1
        if t == 650:
            return 128 if i == 0 else 256
    if case == 0 and i == 0 and 620 <= t < 652:
        return 128
    if case in (0, 2) and i == 3:
        if t == 590:
            return 128 if case == 0 else 256
        if t == 650 and case == 0:
            return 256
        return int(520 <= t < 542)
    if case == 0 and i == 1 and 539 <= t < 555:
        return 128
    if case == 2 and ((i == 0 and 533 <= t < 535) or (i == 1 and t == 538)):
        return 128
    end = {0: (552, 539, 542, 0), 2: (533, 538, 542, 0), 3: (552, 552, 542, 542)}
    close = {(0, 2): 539, (2, 2): 542, (3, 2): 520, (3, 3): 543}
    return 256*int(520 <= t < end[case][i]) + 4*int(t == close.get((case, i)))


def route(rows, lab, button, touch=False, navigation=None):
    house = lab in 'ABCD'
    actor = (272, 0, 304) if house else (1360, 112, 912)
    player = (actor[0], actor[1], actor[2]+31)
    for t in range(250, 930 if touch else 800):
        r = rows[t]
        keys = 2 if t == 300 else 4 if t in (740, 890) else 0
        if 430 <= t < 435 or touch and 520 <= t < 525:
            keys = 1
        elif navigation and 520 <= t < 700:
            keys = gesture(*navigation, t)
        elif t == 520:
            keys = button << 1
        if (r[1] != rows[t-1][1]+1 or r[2:5] != (3 if house else 0, t, 0) or
                r[63] & 65535 != keys or r[9] != 0x8ea4a4 or r[32] != 1 or
                point(r, 33) != actor or point(r, 5) != player):
            raise ValueError(f'{lab} position or input at {t}')
    if rows[462][11] != 1 or rows[463][11] != 7 or not rows[463][12]:
        raise ValueError(f'{lab} initial song')


def check_button(rows, lab, button):
    route(rows, lab, button)
    down = button == 128
    for t in range(463, 800):
        r = rows[t]
        expected = 7
        if down and 522 <= t < 544:
            expected = 8 if t < 526 else 9 if t < 528 else 1
        song = int(down and t >= 544)
        if (r[11] != expected or r[63] >> 16 != (15 if t < 764 else 6) or
                expected == 7 and (not r[12] or r[12] != rows[544 if song else 463][12]
                                   or r[13:15] != (0, song))):
            raise ValueError(f'{lab} playback or close at {t}')
        if lab in 'UVYZ' and t < 740 and r[61] != 1 + (int(down and t >= 521) << 16):
            raise ValueError(f'{lab} cursor, page or prompt at {t}')


def screen(movie, ffmpeg, down, start):
    import numpy as np

    # The door approach also uses the update counter. Skip to the house
    # using the start of the in-room trace, then require a highlighted row.
    frames = dict(marked_frames(movie, ffmpeg, [500, 600], skip_seconds=start//30+7))
    before, after = (frames[t][256:406, 95:300].astype('i2') for t in (500, 600))
    for region, row in ((before, 0), (after, int(down))):
        red, green, blue = region[28+27*row:44+27*row, 130:185].mean(axis=(0, 1))
        if green < 205 or blue < 155 or red > 85:
            raise ValueError(f'Missing highlighted song in {movie}')
    changed = (np.abs(before-after).max(axis=2) > 25).sum()
    if (down and changed < 1000) or (not down and changed > 100):
        raise ValueError(f'Unexpected song list change in {movie} ({changed})')


def check_touch(room, town, i):
    for lab, rows in zip(('ABCD'[i], 'UVYZ'[i]), (room, town)):
        route(rows, lab, 0, touch=True)
        for t in range(463, 930):
            r = rows[t]
            idle = (914, 930, 764, 764)[i]
            expected = 7
            if i == 2 and 536 <= t < 559:
                expected = 8 if t < 542 else 0 if t == 542 else 1
            if (r[63] >> 16 != (15 if t < idle else 6) or r[11] != expected or
                    r[36] != room[t][36]):
                raise ValueError(f'{lab} touch timing at {t}')
            if expected == 7:
                shuffle = i == 2 and t >= 559
                song = rows[559][14] if shuffle else 0
                if (not r[12] or r[12] != rows[559 if shuffle else 463][12] or
                        r[14] != song or shuffle and not 1 <= song <= 6):
                    raise ValueError(f'{lab} touch playback at {t}')
    if i in (0, 1):
        if town[600][61] != (257, 769)[i] or town[800][61] != (1, 769)[i]:
            raise ValueError('Eject or empty-pocket warning')
    elif i == 3 and town[600][61] != 0x1000001:
        raise ValueError('Scroll changed the selection or failed to move one row')


ROUTES = ((5734, 5762), (5741, 5832), (5748, 5776), (5755, 5783), (5797, 5839), (5804, 5846))


def check_replacements(rows, case, i):
    start = {1: (544, 544, 550, 554), 4: (544, 547, 548, 549),
             5: (555, 558, 562, 567)}[case][i]
    for t, song in ((start, 2), (start+100, 0)):
        for tick in range(t-16, t):
            if rows[tick][11] != 1 or rows[tick][14] != song:
                raise ValueError(f'Song {song} load at {tick}')
        handle = rows[t][12]
        for tick in range(t, 620 if song else 800):
            if not handle or rows[tick][11:13] != (7, handle) or rows[tick][14] != song:
                raise ValueError(f'Song {song} playback at {tick}')


def check_navigation(root, case, i):
    source, target = ROUTES[case]
    if (case, i) == (0, 2):
        target = 5811  # Wisp interrupted R5762 Y.
    room = capture(root, source, 'ABCD'[i], ITEMS[i])[0]
    town = capture(root, target, 'UVYZ'[i], ITEMS[i])[0]
    for lab, rows in (('ABCD'[i], room), ('UVYZ'[i], town)):
        route(rows, lab, 0, navigation=(case, i))
    # The room capture must reach the expected selection and close,
    # even when both profiles encountered the same unrelated interruption.
    if case in (1, 4, 5):
        expected = 0
        for rows in (room, town):
            check_replacements(rows, case, i)
    else:
        expected = {0: (0, 0, 5, 4), 2: (1, 4, 5, 3), 3: (0, 0, 0, 5)}[case][i]
    if room[799][14] != expected or room[799][63] >> 16 != 6 or room[799][11] != 7:
        raise ValueError(f'R{source} pair {i} room outcome')
    for t in range(463, 800):
        a, b = room[t], town[t]
        if (a[11] != b[11] or a[14] != b[14] or a[36] != b[36] or
                a[63] != b[63] or bool(a[12]) != bool(b[12])):
            raise ValueError(f'R{target} pair {i} playback or action at {t}')
        if a[11] == 7 and (not a[12] or a[14] > 6):
            raise ValueError(f'R{target} pair {i} invalid playback at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for case, (source, _) in enumerate(ROUTES):
        for i in range(4):
            check_navigation(args.root, case, i)
        print(f'Navigation against R{source} passed')
    for index, (name, button) in enumerate(BUTTONS):
        i = index % 4
        run = 5713 + 7*(index//4)
        for lab in ('ABCD'[i], 'UVYZ'[i]):
            rows, movie = capture(args.root, run, lab, ITEMS[i])
            check_button(rows, lab, button)
            if args.ffmpeg and lab in 'ABCD':
                screen(movie, args.ffmpeg, button == 128, rows[0][1])
        print(f'R{run} {name} passed')
    for i, name in enumerate(('Eject', 'Add', 'Shuffle', 'Scroll')):
        pair = ('ABCD'[i], 'UVYZ'[i])
        room, town = [capture(args.root, 5727, lab, ITEMS[i])[0] for lab in pair]
        check_touch(room, town, i)
        print(f'R5727 {name} passed')


if __name__ == '__main__':
    main()
