"""Verify stereo ownership across distant groups, doors and interrupted song changes."""
import argparse
from pathlib import Path
from struct import pack, unpack

from compare_eject import read

NONE = 0xffffffff
NORMAL = 0x3f800000
QUIET = 0x3e400000


def playback(row, selection, shuffle=False):
    # Layout records store song + 1. The native manager uses a zero-based index.
    if selection:
        if (tuple(row[4:6]) != (selection-1, 7) or not row[7] or row[12] >= 38
                or row[13] != int(shuffle) or row[15] != QUIET):
            raise ValueError(f'Playback mismatch at {row[1]}')
    elif (tuple(row[4:6]) != (NONE, 0) or row[7] or row[12] != NONE or row[13] or row[15] != NORMAL):
        raise ValueError(f'Stale playback at {row[1]}')


def groups(rows, profile, interrupted):
    shuffle = profile == 'D'
    first = rows[1200][10]
    if first not in ((1, 4) if shuffle else (1,)):
        raise ValueError('No original song')
    # The distant group must never inherit playback merely by loading.
    if interrupted:
        # The first two copies lose their actor before the new song binds.
        # The later two have time to select song 3. D may already be on 3.
        restored = first if profile in 'AB' else 4
        checkpoints = [(1200, 0, (first, 0)), (1500, 1, (restored, 0)),
                       (1750, 0, (restored, 0)), (2110, 1, (restored, 0)),
                       (2450, 1, (0, 1)), (2590, 0, (0, 1)), (2900, 1, (0, 1))]
    else:
        second = rows[1780][11]
        if profile == 'B':
            if second:
                raise ValueError('Unrequested source change')
        elif second not in ((1, 4) if shuffle else (4,)):
            raise ValueError('Missing second selection')
        owners = (0, second) if second else (first, 0)
        checkpoints = [(1200, 0, (first, 0)), (1400, 1, (first, 0))]
        checkpoints += [(t, area, owners) for t, area in
                        ((1780, 1), (1960, 0), (2300, 1), (2600, 0), (2900, 1))]
    for row in rows[1200:]:
        if (row[2] != 0x7ffe or tuple(row[8:10]) != (0x2c46, 0x2cfe)
                or sum(bool(x) for x in row[10:12]) != 1):
            raise ValueError(f'Lost or duplicated selection at {row[1]}')
    for tick, area, owners in checkpoints:
        r = rows[tick]
        if (r[0]//32 != (85 if area else 40) or r[6].bit_count() != 1
                or tuple(r[10:12]) != owners or r[14] != (15 if interrupted and tick == 1200 else 6)):
            raise ValueError(f'Wrong group or owner at {tick}')
        expected_shuffle = shuffle and (not interrupted or tick == 1200)
        playback(r, owners[area], expected_shuffle)


def doors(rows, profile):
    song = rows[640][10]
    if song not in {'A': (1, 4), 'B': (1,), 'C': (4,), 'D': (0,)}[profile]:
        raise ValueError('Wrong selection before first door')
    for row in rows[640:]:
        if row[8] != 0x2c46 or row[10] != song or row[2] != 0x7ffe:
            raise ValueError(f'Selection changed at {row[1]}')
    for tick in (640, 1230, 2050, len(rows)-1):
        if rows[tick][3] or rows[tick][6].bit_count() != 1:
            raise ValueError(f'Missing town actor at {tick}')
        playback(rows[tick], song, profile == 'A')
    for visit, start in enumerate((650, 1331), 1):
        # The player starts the doorway animation during the 30-update return.
        ramp = rows[start+2:start+32]
        for k, row in enumerate(ramp, 1):
            level = unpack('<f', pack('<I', row[11]))[0]
            expected = 0.1875 + (1-0.1875)*k/30 if song else 1
            if not abs(level-expected) < 0.0001 or row[15] != NORMAL:
                raise ValueError(f'Theme interrupted at {row[1]}')
        if not any(r[14] == 68 for r in ramp):
            raise ValueError('Missing door action during fade')
        inside = rows[start+150]
        if inside[3] != 3 or inside[6] or inside[9] != visit or inside[11] != NORMAL:
            raise ValueError(f'Wrong room on visit {visit}')
        playback(inside, 0)


# Each row describes a pair of isolated runs for both stereo models.
PAIRS = ((817, 840, 1060), (823, 834, 2740), (825, 835, 1260),
         (829, 849, 4140), (830, 836, 1060), (833, 839, 1060))
FIRST = ((826, 846, 4140), (827, 847, 4140), (828, 848, 4140))
REPEATS = ((826, 850, 4140), (827, 851, 4140), (828, 856, 4140),
           (826, 854, 4140), (827, 855, 4140))


def rapid_input(rows, run, profile):
    for k in range(8):
        start = 400 + 450*k
        delay = 1 + 4*k + 'BADC'.index(profile)
        listening, stopped = rows[start+80], rows[start+260]
        if listening[5] != 7 or not listening[7] or stopped[5] or stopped[4] != NONE:
            raise ValueError(f'Incomplete playback cycle at {start}')
        if run == 828:
            if not listening[13] or any(r[4] != listening[4] for r in rows[start+16:start+186]):
                raise ValueError(f'Unstable shuffle at {start}')
        elif listening[4] != int(run == 829 and delay >= 23):
            raise ValueError(f'Wrong selection at delay {delay}')
        if run == 829:
            continue
        closed = delay >= (12 if run == 827 else 24) or (run == 826 and delay == 1)
        if (stopped if run == 827 else listening)[14] != (6 if closed else 15):
            raise ValueError(f'Wrong response to B at delay {delay}')


def compare(house, town, run, profile):
    if len(house) != len(town) or not any(row[5] == 7 for row in house):
        raise ValueError('Missing playback')
    for tick in range(360, len(house)):
        a, b = house[tick], town[tick]
        # The indoor player uses action 98 for the reach, the outdoor
        # animation hook uses 196 for the same interval.
        if (196 if a[14] == 98 else a[14]) != b[14]:
            raise ValueError(f'Action at {tick}')
        for field in (0, 2, 5, 8, 9, 10, 11, 12, 13, 15):
            if a[field] != b[field]:
                raise ValueError(f'Field {field} at {tick}')
        if bool(a[7]) != bool(b[7]):
            raise ValueError(f'Handle at {tick}')
        if run == 828 and a[4] != NONE:
            for row in (a, b):
                if not 0 <= row[4] < 91 or not row[8+row[4]//32] & (1 << (row[4]%32)):
                    raise ValueError(f'Invalid shuffle selection at {tick}')
        elif a[4] != b[4]:
            raise ValueError(f'Song at {tick}')
    if 826 <= run <= 829:
        rapid_input(town, run, profile)
    if run == 823:
        for trial in range(8):
            delay = 10 + 4*trial + 'BADC'.index(profile)
            sample = 605 + 250*trial + delay + 24
            if town[sample][14] != (6 if delay >= 24 else 15):
                raise ValueError(f'Wrong close for delay {delay}')
    if run == 825:
        expected = {'B': 0, 'A': 1, 'D': 45, 'C': 87}[profile]
        if town[1050][4:6] != (expected, 7):
            raise ValueError('Reopened on wrong row')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D Vapecord folders')
    parser.add_argument('--repeat-only', action='store_true',
                        help='Exclude the first three long trials to diagnose repeatability')
    args = parser.parse_args()
    for profile, folder in zip('ABCD', args.profiles):
        for number in (843, 844, 845):
            rows = read(folder/f'Pa{number}.bin', 3200)
            try:
                if number == 845:
                    doors(rows, profile)
                else:
                    groups(rows, profile, number == 844)
            except ValueError as exc:
                raise ValueError(f'R{number} {profile} {exc}') from exc
        print(f'{profile} passed group transfers, interrupted switches and two house visits')
    failures = []
    cases = PAIRS + (() if args.repeat_only else FIRST) + REPEATS
    for indoor, outdoor, length in cases:
        matched = 0
        for profile, folder in zip('ABCD', args.profiles):
            house, town = (read(folder/f'Pa{run}.bin', length) for run in (indoor, outdoor))
            try:
                compare(house, town, indoor, profile)
            except ValueError as exc:
                failures.append(f'R{indoor}/R{outdoor} {profile} {exc}')
            else:
                matched += 1
        print(f'R{indoor}/R{outdoor} {matched}/4 matched')
    if failures:
        raise SystemExit('\n'.join(failures))


if __name__ == '__main__':
    main()
