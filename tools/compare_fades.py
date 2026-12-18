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


def check_reaches(house, town):
    """Compare action timing while checking which handler received each A edge."""
    if len(house) != len(town) or len(town) <= 281:
        raise ValueError('Incomplete reach capture')
    presses = 0
    for tick in range(281, len(town)):
        previous, row = town[tick-1:tick+1]
        edge = previous[11] & 1 and not town[tick-2][11] & 1
        expected = house[tick][14] == 98 and house[tick-1][14] == 6
        if bool(edge) != expected:
            raise ValueError(f'Input mismatch at {tick-1}')
        if edge:
            if previous[3] != 0x00800000 or previous[14] != 6:
                raise ValueError(f'Wrong approach at {tick-1}')
            if row[8] & 6 != 6:
                raise ValueError(f'Missed press at {tick}, hook bits {row[8]}, '
                                 f'nearest squared distance {previous[9]}')
            presses += 1
        elif row[8] & 2:
            raise ValueError(f'Unexpected press at {tick}')
        action = house[tick][14]
        if row[14] != (196 if action == 98 else action):
            raise ValueError(f'Action at {tick}')
    if not presses:
        raise ValueError('No presses')
    return presses


def nearby(rows, profile, retry):
    """Verify both sides of the R860/R861 proximity control."""
    lateral = {'B': 18, 'A': 21, 'D': 26, 'C': 36}[profile]
    before = rows[485]
    if (before[3] != 0x00800000 or before[9] != lateral*lateral + 17*17
            or before[11] != 1 or before[14] != 6):
        raise ValueError('Wrong villager or player position')
    if lateral == 36:
        start = 486
    else:
        if any(r[8] & 2 or r[14] != 6 for r in rows[486:881]):
            raise ValueError('Furniture took the blocked press')
        start = None
    if retry and (rows[880][9] <= 36*36 or rows[880][11] != 1 or rows[880][14] != 6):
        raise ValueError('Missing clear retry')
    for tick in (start, 881 if retry else None):
        if tick is None:
            continue
        if rows[tick][8] & 6 != 6 or [r[14] for r in rows[tick:tick+3]] != [196, 196, 15]:
            raise ValueError(f'Failed reach at {tick}')


def conversation(rows):
    """R863, R865 and R867 have separate screen evidence of native dialogue."""
    if (rows[485][11] != 1 or rows[485][14] != 6 or rows[485][3] >> 24 != 0
            or rows[485][9] > 48**2):
        raise ValueError('Missing conversation setup')
    for row in rows[486:576]:
        if row[14] != 15 or row[8] & 2 or row[4] != NONE or row[7]:
            raise ValueError(f'Furniture interference during dialogue at {row[1]}')


def after_conversation(rows):
    idle = next((r[1] for r in rows[590:] if r[14] == 6), None)
    if idle is None or idle+234 >= len(rows):
        raise ValueError('No time for retry after dialogue')
    tap = idle+120
    if (rows[tap][9] < 80**2 or rows[tap][11] != 1 or rows[tap][14] != 6
            or rows[tap+1][8] & 6 != 6
            or [r[14] for r in rows[tap+1:tap+4]] != [196, 196, 15]):
        raise ValueError('Missing reach after dialogue')
    if any(r[8] & 2 or r[7] for r in rows[486:tap+1]):
        raise ValueError('Early stereo response')
    if (rows[tap+90][11] != 2 or rows[tap+113][14] != 15 or rows[tap+114][14] != 6
            or any(tuple(r[4:6]) != (0, 7) or not r[7] for r in rows[tap+78:])):
        raise ValueError('Playback or close failed after dialogue')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D Vapecord folders')
    parser.add_argument('--repeat-only', action='store_true',
                        help='Exclude the first three long trials to diagnose repeatability')
    parser.add_argument('--reaches', action='store_true',
                        help='Check A presses, nearby villagers and dialogue recovery separately')
    args = parser.parse_args()
    if args.reaches:
        for profile, folder in zip('ABCD', args.profiles):
            for run in range(857, 860):
                house, town = (read(folder/f'Pa{v}.bin', 4140) for v in (run-31, run))
                try:
                    count = check_reaches(house, town)
                except ValueError as exc:
                    raise ValueError(f'R{run} {profile} {exc}') from exc
                print(f'R{run} {profile} matched {count} presses and action timing')
            for run in (860, 861):
                rows = read(folder/f'Pa{run}.bin', 1000)
                try:
                    nearby(rows, profile, run == 861)
                except ValueError as exc:
                    raise ValueError(f'R{run} {profile} {exc}') from exc
            for run, length in ((863, 1000), (865, 2600), (867, 2600)):
                try:
                    rows = read(folder/f'Pa{run}.bin', length)
                    conversation(rows)
                    if run == 867:
                        after_conversation(rows)
                except ValueError as exc:
                    raise ValueError(f'R{run} {profile} {exc}') from exc
            print(f'{profile} passed proximity, retry and conversation controls')
        return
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
