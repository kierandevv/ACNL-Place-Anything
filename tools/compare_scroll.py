"""Check selector navigation against indoor EUR Welcome amiibo traces."""
import argparse
from pathlib import Path

from compare_eject import buttons, read


# House, town, house length, town length. A/B use 2C46, C/D use 2CFE.
CASES = (
    (724, 738, 1700, 3040), (726, 748, 3040, 3040), (729, 736, 1760, 3040),
    (730, 746, 1760, 3040), (731, 743, 3040, 3040), (732, 735, 3040, 3040),
    (733, 749, 3040, 3040), (741, 750, 1820, 3040), (742, 752, 1820, 1820),
    (753, 754, 1820, 1820), (755, 760, 1820, 1820), (761, 762, 1820, 1820),
    (724, 757, 1700, 1820), (729, 758, 1760, 1820), (741, 759, 1820, 1820),
    (763, 765, 2440, 2440), (766, 767, 2440, 2440), (769, 772, 2580, 2580),
    (770, 773, 2580, 2580), (774, 782, 2580, 2580), (775, 783, 2580, 2580),
    (776, 784, 2580, 2580), (777, 785, 2580, 2580), (778, 786, 2120, 2580),
    (779, 787, 2120, 2580), (780, 788, 2120, 2580), (769, 789, 2580, 2580),
    (770, 790, 2580, 2580), (791, 796, 1860, 1860), (792, 797, 1860, 1860),
    (793, 798, 1860, 1860), (794, 799, 1360, 1900), (795, 800, 1360, 1900),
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


def warning_timing(rows, run, profile):
    """Check both sides of the input boundary, even if two bad traces agree."""
    entering = profile in 'BD'
    full = run != 774 and profile in 'CD'
    if entering:
        first, accepted = 13, 16
    else:
        # Dismissal starts at touch release or at the button press.
        # The driver varies the delay after the one-update input ends.
        first = 28 if run == 774 else 21
        controller = run == 770 or (run == 774 and profile == 'C')
        accepted = (31 if run == 774 else 23) - int(controller)
    for trial in range(8):
        base = 560 + 240*trial
        before = rows[base]
        after = rows[base+144]
        if before[4] != 0 or before[5] != 7 or before[14] != 15:
            raise ValueError(f'Missing starting song at {base}')
        if before[11] != int(not full) or before[12] or after[14] != 15:
            raise ValueError(f'Invalid warning setup at {base}')
        expected = int(first+trial >= accepted)
        if after[4] != expected or after[5] != 7:
            raise ValueError(f'Wrong response to delay {first+trial} at {base}')


def removal_timing(rows, run, profile):
    """Verify transfer and selection separately from the paired trace."""
    if run == 778:
        # Four fresh free slots. Each previous disc is cleared in the
        # disposable test fixture before the next removal.
        for k in range(4):
            start = 400*(k+1)
            if rows[start+209][2] != 0x7ffe or rows[start+210][2] != 0x212b+k:
                raise ValueError(f'Wrong transfer for disc {k}')
            if rows[start+300][4:6] != (k+1, 7):
                raise ValueError(f'No playback after disc {k}')
        return
    accepted = run != 780 and (run != 775 or profile in 'CD')
    transfer = {'D': 606, 'C': 607}.get(profile) if run == 775 else 685
    for t in range(560, 900):
        moved = accepted and t >= transfer
        if rows[t][2] != (0x212b if moved else 0x7ffe) or bool(rows[t][8] & 1) == moved:
            raise ValueError(f'Wrong disc or library at {t}')
    expected = 0 if not accepted else 0xffffffff if run in (776, 777) else 1
    if rows[900][4] != expected:
        raise ValueError('Wrong track after removal')


def duplicate_entry(rows, run, profile):
    tap = 1298 + 4*(run-791) + 'BADC'.index(profile)
    accepted = tap >= 1306
    for t in range(886, len(rows)):
        row = rows[t]
        picker = t < 1296 or (accepted and tap+2 <= t < 1521)
        if (row[3] == 11) != picker:
            raise ValueError(f'Unexpected picker response at {t}')
        if row[2] != 0x212b or tuple(row[8:11]) != (9, 0, 0):
            raise ValueError(f'Lost duplicate at {t}')
    if rows[1750][4] != (0 if accepted else 3):
        raise ValueError('Incorrect song after duplicate warning')


def compare(house, town, run, profile):
    item = 0x2c46 if profile in 'AB' else 0x2cfe
    start = SHUFFLE_START[profile] if run == 724 else 926
    if len(town) < len(house) or not any(row[5] == 7 for row in house[420:]):
        raise ValueError('Missing playback')
    if run in (769, 770, 774):
        warning_timing(house, run, profile)
    if 775 <= run <= 780:
        removal_timing(house, run, profile)
    if 791 <= run <= 793:
        duplicate_entry(town, run, profile)
    if run in (794, 795):
        transfer = 729 if run == 795 else {'A': 684, 'B': 684, 'C': 605, 'D': len(house)}[profile]
        for tick in range(560, len(house)):
            if house[tick][2] != (0x212b if tick >= transfer else 0x7ffe):
                raise ValueError(f'Wrong confirmation time at {tick}')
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
    for indoor, outdoor, length, town_length in CASES:
        for profile, folder in zip('ABCD', args.folders):
            house = read(folder / f'Pa{indoor}.bin', length)
            town = read(folder / f'Pa{outdoor}.bin', town_length)
            try:
                compare(house, town, indoor, profile)
            except ValueError as exc:
                raise ValueError(f'R{indoor} vs R{outdoor} {profile} {exc}') from exc
        print(f'R{indoor} vs R{outdoor} passed on A-D')
    for index, folder in enumerate(args.folders):
        buttons(folder, index, 801)
    print('R801 controller and changed-pocket checks passed')


if __name__ == '__main__':
    main()
