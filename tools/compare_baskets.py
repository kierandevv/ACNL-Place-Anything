"""Compare native wardrobe basket transfers inside, outside and at 32 actors."""
import argparse
from pathlib import Path

from compare_field_actions import ALL, BLOCKED, EMPTY, transitions
from compare_turn_pickup import read


def basket(rows, large):
    shelf = 8 if large else 7
    start = 0x72018 if large else 0x2001
    bundle = 0x82018 if large else 0x12018
    remainder = 0x72018 if large else 0x12001
    for t in range(390, 1450):
        row = rows[t]
        apple = EMPTY if 635 <= t < 1169 else 0x2001
        pocket = (start if t < 635 else EMPTY if 785 <= t < 935 else
                  bundle if t < 1169 else remainder)
        stored = bundle if 785 <= t < 935 else EMPTY
        if (row[9], row[2], row[shelf]) != (apple, pocket, stored):
            raise ValueError(f'Unexpected split, merge or transfer at {t}')


def dense(rows, keep):
    handle = rows[350][10]
    transitions(rows, 5, [(0, 0), (414, 61), (1307, 0)])
    for t in range(350, len(rows)):
        row = rows[t]
        swapped = t >= 785 and (not keep or t < 935)
        split = keep and t >= 1169
        expected = (0x2c4c if swapped else 0x72018 if t < 635 or split else 0x82018,
                    0x82018 if swapped else 0x2c4c,
                    0x2001 if t < 635 or split else EMPTY)
        if (row[2], row[7], row[8]) != expected or row[12] != 0x2a44:
            raise ValueError(f'Unexpected basket or stereo at {t}')
        transferred = not keep and t >= 1307
        if row[13:15] != ((1, 0) if transferred else (0, 1)):
            raise ValueError(f'Wrong saved song owner at {t}')
        if 1600 <= t < 1740 and (row[6] or row[9:12] != (0, 0, 0)):
            raise ValueError(f'Failed to stream out at {t}')
        if 1480 <= t < 1840:
            continue
        if (row[6] != (ALL ^ 0x100 if transferred else ALL)
                or row[9] != (5 if transferred else 9) or not row[10] or row[11] != 7
                or (t < 1480 and row[10] != handle)):
            raise ValueError(f'Unexpected display or interrupted music at {t}')


def pair(house, town, large, overflow):
    shelf = 8 if large else 7
    for t in range(390, 1450):
        h, a = house[t], town[t]
        if any(h[k] != a[k] for k in (2, 4, 5, shelf, 9, 15)):
            raise ValueError(f'House and town differ at {t}')
        if a[5] != (61 if 414 <= t < 1307 else 0) or a[6] != 1:
            raise ValueError(f'Unexpected wardrobe state at {t}')
        if overflow:
            total = 0
            for item in (a[2], a[9], a[shelf]):
                if item == 0x2001:
                    total += 1
                elif item & 0xffff == 0x2018 and 1 <= item >> 16 <= 8:
                    total += 1+(item >> 16)
                elif item != EMPTY:
                    raise ValueError(f'Unexpected fruit value at {t}')
            if total != (12 if large else 10):
                raise ValueError(f'Fruit count changed at {t}')
    if not overflow:
        basket(town, large)
        return
    # A full destination swaps with the source. Otherwise fill to nine
    # and leave the excess in the source, even across a storage round trip.
    source = 0x52018 if large else 0x2001
    target = 0x52018 if large else 0x82018
    left = 0x22018 if large else 0x82018
    right = 0x82018 if large else 0x2001
    window = town[390:1450]
    transitions(window, 9, [(0, source), (245, left), (705, right)])
    transitions(window, 2, [(0, target), (245, right), (395, EMPTY), (545, right), (705, left)])
    transitions(window, shelf, [(0, EMPTY), (395, right), (545, EMPTY)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('town', 'house', 'stored', 'playing'):
        parser.add_argument(name, type=Path, help='Two profile directories', nargs=2)
    args = parser.parse_args()
    for i in range(2):
        stored = read(args.stored[i] / 'Pa555.bin', 1900)
        basket(stored, i)
        mask = ALL ^ 0x100 if i else BLOCKED
        for t in range(390, 1900):
            if (t < 1480 or t >= 1840) and stored[t][6] != mask:
                raise ValueError(f'Changed displays after storage transfer at {t}')
            if 1600 <= t < 1740 and stored[t][6]:
                raise ValueError(f'Failed to stream out at {t}')
        dense(read(args.playing[i] / 'Pa556.bin', 1900), not i)
        for trial in (557, 558):
            name = f'Pa{trial}.bin'
            pair(read(args.house[i] / name, 1480), read(args.town[i] / name, 1480), i, trial == 558)
        print(f'Profile pair {i+1} verified')
