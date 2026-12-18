"""Check selector navigation against indoor EUR Welcome amiibo traces."""
import argparse
from pathlib import Path

from compare_eject import read


# House, town, house length. A/B use 2C46, C/D use 2CFE.
CASES = (
    (724, 738, 1700), (726, 748, 3040), (729, 736, 1760),
    (730, 746, 1760), (731, 743, 3040), (732, 735, 3040),
    (733, 749, 3040), (741, 750, 1820), (742, 752, 1820),
    (753, 754, 1820), (755, 760, 1820),
    (761, 762, 1820), (724, 757, 1700), (729, 758, 1760), (741, 759, 1820),
    (763, 765, 2440), (766, 767, 2440),
)
SHUFFLE_START = {'A': 491, 'B': 436, 'C': 662, 'D': 926}


RESUME = {
    763: {'A': 1661, 'B': 1536},
    766: {'A': 1661, 'B': 1531, 'C': 1536, 'D': 1532},
}


def duplicate(row, t, run, profile):
    # The room keeps its own menu ID. Only the town enters picker 11.
    if row[2] != 0x212b or tuple(row[8:11]) != (9, 0, 0):
        raise ValueError(f'Duplicate disc or library changed at {t}')
    picking = 886 <= t < 1296 or RESUME[run].get(profile, 1861) <= t < 1861
    if (row[3] == 11) != picking:
        raise ValueError(f'Registration picker at {t}')


def compare(house, town, run, profile):
    item = 0x2c46 if profile in 'AB' else 0x2cfe
    start = SHUFFLE_START[profile] if run == 724 else 926
    if len(town) < len(house) or not any(row[5] == 7 for row in house[420:]):
        raise ValueError('Missing playback')
    chosen = None
    for t in range(360, len(house)):
        a, b = house[t], town[t]
        if run in RESUME:
            duplicate(b, t, run, profile)
        if a[0] != item or b[0] != item:
            raise ValueError(f'Wrong stereo at {t}')
        # Menu IDs, actor slots and sound addresses are scene-specific.
        for i in (2, 5, 8, 9, 10, 11, 12, 13, 14, 15):
            if a[i] != b[i]:
                raise ValueError(f'Field {i} differs at {t} ({a[i]} vs {b[i]})')
        if bool(a[7]) != bool(b[7]):
            raise ValueError(f'Playback handle at {t}')
        if start <= t < 926:
            # Only the random song ID may differ. Check both selections
            # are registered and stay fixed up to the manual handoff.
            if chosen is None:
                chosen = (a[4], b[4])
            if chosen != (a[4], b[4]) or b[13] != int(t > start):
                raise ValueError(f'Unstable shuffle at {t}')
            for row in (a, b):
                song = row[4]
                if not 0 <= song < 91 or not row[8+song//32] & (1 << (song%32)):
                    raise ValueError(f'Unregistered shuffle at {t}')
        elif a[4] != b[4]:
            raise ValueError(f'Song differs at {t} ({a[4]} vs {b[4]})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs=4, type=Path, help='Vapecord folders A B C D')
    args = parser.parse_args()
    for indoor, outdoor, length in CASES:
        for profile, folder in zip('ABCD', args.folders):
            house = read(folder / f'Pa{indoor}.bin', length)
            town_length = 3040 if outdoor < 752 else max(1820, length)
            town = read(folder / f'Pa{outdoor}.bin', town_length)
            try:
                compare(house, town, indoor, profile)
            except ValueError as exc:
                raise ValueError(f'R{indoor} vs R{outdoor} {profile} {exc}') from exc
        print(f'R{indoor} vs R{outdoor} passed on A-D')


if __name__ == '__main__':
    main()
