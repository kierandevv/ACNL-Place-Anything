"""Compare EUR WA selector, pocket transfers and natural shuffle transitions."""
import argparse
from pathlib import Path

from compare_eject import read

EMPTY = 0x7ffe
STOP = 0xffffffff


def shuffle(rows, profile):
    change = rows[-1][3]
    previous = 3 if profile < 2 else 0
    following = 3-previous
    if not 830 < change < len(rows)-400:
        raise ValueError('Missing natural song transition')
    if rows[800][4:6] != (previous, 7) or rows[change+100][4:6] != (following, 7):
        raise ValueError('Wrong shuffle pair')
    # A cancels. B and D keep the earlier prompt open across the switch.
    # C opens the prompt after the new song has taken over.
    for t in range(change+100, change+400):
        row = rows[t]
        moved = profile != 0 and t >= change+209
        ejected = following if profile == 2 else previous
        now = STOP if moved and profile == 2 else following
        if (row[2] != (0x212b + ejected if moved else EMPTY)
                or row[8] != (9 ^ (1 << ejected) if moved else 9)
                or row[4] != now or row[13] != (now+1 if now != STOP else 0)):
            raise ValueError(f'Wrong prompt target or saved selection at {t}')
    if profile == 0 and not any(r[4:6] == (previous, 7) for r in rows[change+400:]):
        raise ValueError('Shuffle did not resume after cancellation')


def registration(house, town):
    for t in range(715, 1800):
        a, b = house[t], town[t]
        for field in (0, 2, 4, 5, 8, 9, 10, 11, 12, 14, 15):
            if a[field] != b[field]:
                raise ValueError(f'Registration field {field} at {t}')
        if bool(a[7]) != bool(b[7]):
            raise ValueError(f'Playback handle at {t}')
    if town[1295][2] != 0x212c or town[1296][2] != EMPTY or town[1296][8] != 11:
        raise ValueError('Registration did not move the new song')
    if town[1400][4:6] != (1, 7) or town[1400][13] != 2 or town[1799][14] != 6:
        raise ValueError('Wrong autoplay selection or close')


def paging(rows, profile):
    tick = 515 if profile < 2 else 660
    if rows[tick][4:6] != (90, 7) or rows[tick][13] != 91:
        raise ValueError('Final song missing after paging')
    song = 1 if profile < 2 else 0
    if rows[790][4:6] != (song, 7) or rows[790][13] != song+1:
        raise ValueError('First page did not wrap correctly')


def repeat(rows, item, song):
    for t in range(350, 1800):
        row = rows[t]
        moved = t >= 1096
        if (row[0] != item or row[6] != 0xffffffff or row[13] != item
                or row[2] != (EMPTY if moved else 0x212b + song)
                or row[8:11] != (9 if moved else 9 ^ (1 << song), 0, 0)
                or row[15] != (song + 1 if t >= 1097 else 0)):
            raise ValueError(f'Unexpected 32-piece registration state at {t}')
        if t >= 1113 and (row[4:6] != (song, 7) or not row[7]):
            raise ValueError(f'Registered song stopped at {t}')
    if rows[1500][14] != 15 or rows[1534][14] != 6:
        raise ValueError('Selector closed at the wrong time')


def restart(rows, item, song):
    for t, row in enumerate(rows):
        if (row[0] != item or row[2] != EMPTY or row[8:14] != (9, 0, 0, 1, 0, item)
                or row[15] != song + 1):
            raise ValueError(f'Record, library or saved selection changed at {t}')
        if row[4] not in (STOP, song):
            raise ValueError(f'Wrong song at {t}')
        if 34 <= t < 1150 or t >= 1684:
            if row[6] != 0xffffffff or row[4:6] != (song, 7) or not row[7]:
                raise ValueError(f'Incomplete restoration at {t}')
        if 1246 <= t < 1650 and row[4:8] != (STOP, 0, 0, 0):
            raise ValueError(f'Playback or actors still active at {t}')
    if rows[557][14] != 15 or rows[924][14] != 6:
        raise ValueError('Reopening or closing the restored stereo failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--cold', nargs=2, type=Path, metavar=('Q', 'R'))
    args = parser.parse_args()
    if args.cold:
        for folder, item, song in zip(args.cold, (0x2c46, 0x2cfe), (0, 3)):
            repeat(read(folder / 'Pa620.bin', 1800), item, song)
            repeat(read(folder / 'Pa623.bin', 1940), item, song)
            restart(read(folder / 'Pa622.bin', 2300), item, song)
        print('Both 32-piece registration, restart and streaming checks passed')
    for i, folder in enumerate(args.profiles):
        def capture(run, count=2100):
            return read(folder / f'Pa{run}.bin', count)

        shuffle(capture(611, 5800), i)
        paging(capture(617, 1900), i)
        base = capture(619)
        retry = capture(618)
        if i in (1, 3):
            registration(capture(610), base)
        else:
            song = 3 if i else STOP
            for trial, expected in ((base, 0x212c), (retry, 0x212d if i else 0x1212c)):
                if any(row[2] != expected or row[8] != 9 or row[4] != song
                       for row in trial[1300:]):
                    raise ValueError('Cancellation or changed record consumed an item')
        flags = capture(616)
        if i == 0:
            if flags[1650][3] != 11 or flags[-1][2] != 0x212b or flags[-1][8] != 9:
                raise ValueError('Duplicate did not return to picker intact')
        elif i == 2:
            if flags[-1][2] != 0x212c or flags[-1][13] != 1 or flags[-1][8] != 9:
                raise ValueError('Flagged pocket was changed')
        elif flags[1400][2] != EMPTY or flags[1400][8] != 11 or flags[1400][4:6] != (1, 7):
            raise ValueError('Valid record with upper bits did not play')
    print('Shuffle, last-page input, registration, cancellation and stale records passed')


if __name__ == '__main__':
    main()
