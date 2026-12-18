"""Compare EUR WA selector, pocket transfers and natural shuffle transitions."""
import argparse
import struct
from pathlib import Path

from compare_display import blocks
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


def same_position(a, b, depth=640):
    for col, offset in ((4, 1056), (5, depth)):
        x, y = struct.unpack('<ff', struct.pack('<II', a[col], b[col]))
        if y - x != offset:
            return False
    return True


def check_reach(house, town, length):
    # Action 196 runs both the indoor reach (98) and hold (99) clips
    # outside. The actor-specific action handlers are absent in town.
    standing = max(2, length) + 1
    for age in range(150):
        a, b = house[age], town[age]
        if length < 18:
            expected = 98 if 1 <= age < standing else 15 if standing <= age < 114 else 6
            menu = 98 if standing + 3 <= age < 113 else 0
        else:
            expected = 98 if 1 <= age < 19 else 99 if age == 19 else 6
            menu = 0
        if (a[14] != expected or a[3] != menu
                or b[14] != (196 if expected in (98, 99) else expected)):
            raise ValueError(f'Wrong reach or standing action at {length=}, {age=}')
        if a[2] != b[2] or (age == 2 and a[2] != 159) or a[6] != b[6]:
            raise ValueError(f'Clip or yaw mismatch at {length=}, {age=}')
        if not same_position(a, b):
            raise ValueError(f'Player moved at {length=}, {age=}')
        if a[0] != b[0] or a[8:14] != b[8:14] or a[15] != b[15]:
            raise ValueError(f'Item or resident changed at {length=}, {age=}')


def reach_routes(folder, item):
    house = read(folder / 'Pa676.bin', 3460)
    town = read(folder / 'Pa677.bin', 3460)
    for length in range(1, 19):
        start = 280 + (length - 1) * 170
        if house[start][0] != item:
            raise ValueError('Wrong stereo in duration test')
        check_reach(house[start:start+150], town[start:start+150], length)


def player_models(profiles):
    expected = {
        0x2adb, 0x2b82, 0x2c47, 0x2c48, 0x2c4e, 0x2c4f, 0x2c50,
        0x2cfe, 0x2d8a, 0x2dae, 0x2def, 0x2e94, 0x2a5e,
        0x2a4b, 0x2a95, 0x2c49, 0x2c4a, 0x2c4b, 0x2c4c, 0x2c4d,
        0x2d61, 0x2e18, 0x2e96, 0x30a0, 0x30c5, 0x2c46,
    }
    for indoor, outdoor in ((1, 0), (3, 2)):
        left = list(blocks((profiles[indoor] / 'Pa684.bin').read_bytes()))
        right = list(blocks((profiles[outdoor] / 'Pa684.bin').read_bytes()))
        if len(left) != 13 or len(right) != 13:
            raise ValueError('Missing music player trials')
        for house, town in zip(left, right):
            if len(house) != 780 or len(town) != 780:
                raise ValueError('Incomplete music player trial')
            item = house[0][0]
            if item not in expected:
                raise ValueError(f'Unexpected or repeated stereo {item:04X}')
            expected.remove(item)
            for t in range(270, 780):
                a, b = house[t], town[t]
                action = 196 if a[14] in (98, 67) else a[14]
                if (a[0] != item or b[0] != item or not same_position(a, b)
                        or a[2] != b[2] or a[6:12] != b[6:12]
                        or bool(a[12]) != bool(b[12]) or a[13] != b[13] or b[14] != action
                        or a[15] != b[15] or a[15] != (EMPTY if t < 631 else item)):
                    raise ValueError(f'{item:04X} selector or pickup mismatch at {t}')
                if t in (283, 418) and a[14] != 15:
                    raise ValueError(f'{item:04X} did not enter standing interaction')
                if t == 493 and (a[7] != 3 or a[11] != 7 or not a[12]):
                    raise ValueError(f'{item:04X} failed to start playback')
                if t == 779 and (a[11] or a[12] or a[14] != 6):
                    raise ValueError(f'{item:04X} still active after pickup')


def tabletop_pair(house, town, item, far):
    if len(house) != 1160 or len(town) != 1160:
        raise ValueError('Incomplete tabletop capture')
    for t in range(530, 1160):
        a, b = house[t], town[t]
        action = 196 if a[14] in (98, 67, 99) else a[14]
        pocket = item if 894 <= t < 1008 else 0x29f0 if t >= 1021 else EMPTY
        if (a[0] != item or b[0] != item or not same_position(a, b, 608)
                or a[2] != b[2] or a[6:12] != b[6:12]
                or bool(a[12]) != bool(b[12]) or a[13] != b[13] or b[14] != action
                or a[15] != pocket or b[15] != pocket):
            raise ValueError(f'{item:04X} tabletop mismatch at {t}')
    if far:
        if any(row[3] or row[11] or row[14] == 15 for row in house[530:890]):
            raise ValueError('Activated a player across the table')
    elif (house[543][14] != 15 or house[678][14] != 15 or house[753][7] != 3
          or house[753][11] != 7 or not house[753][12]):
        raise ValueError('Near stereo failed to open or play')
    if house[892][2] != (167 if far else 166) or house[1022][2] != 37:
        raise ValueError('Incorrect tabletop or support pickup animation')
    if house[1159][11] or house[1159][12] or house[1159][14] != 6:
        raise ValueError('Player still active after table pickup')


def tabletop_models(profiles, run, far):
    for indoor, outdoor, items in (
        (1, 0, (0x2c46, 0x2c48, 0x2c4e, 0x2c4f, 0x2c50, 0x2cfe, 0x2dae)),
        (3, 2, (0x2a95, 0x2c4a, 0x2c4b, 0x2c4c, 0x2c4d, 0x2e96, 0x2c46)),
    ):
        name = f'Pa{run}.bin'
        left = list(blocks((profiles[indoor] / name).read_bytes()))
        right = list(blocks((profiles[outdoor] / name).read_bytes()))
        if len(left) != len(items) or len(right) != len(items):
            raise ValueError('Missing tabletop music player trials')
        for house, town, item in zip(left, right, items):
            tabletop_pair(house, town, item, far)


def two_players(house, town, floor, first, reference):
    # The native slots and handles have different addresses in each scene.
    # Check continuity inside each run, plus source identity across scenes.
    pickup = 1691 if floor else 1694
    for rows in (house, town):
        source, handle = rows[913][9], rows[913][12]
        if source == STOP or not handle or rows[913][8] != 0x2c46:
            raise ValueError('First player never started')
        end = pickup if first else 1416
        if any(r[9] != source or r[12] != handle for r in rows[913:end]):
            raise ValueError('Playing song moved to another player or restarted')
        if not first and (rows[1439][7] != 3 or rows[1439][9] in (source, STOP)
                          or rows[1439][8] != rows[1439][0]):
            raise ValueError('New song did not start at the second player')
        if (rows[pickup][15] != (0x2c46 if first else rows[pickup][0])
                or rows[pickup+6][11] != 7 or rows[pickup+7][11] != 8
                or any(r[7] != STOP or r[11] or r[12] for r in rows[pickup+13:])):
            raise ValueError('Active player did not stop after pickup')
    tails = []
    for t in range(790, 2240):
        a, b = house[t], town[t]
        if (a[0] != b[0] or a[2] != b[2] or a[6:9] != b[6:9] or a[11] != b[11]
                or bool(a[12]) != bool(b[12]) or a[15] != b[15]
                or b[14] != (196 if a[14] in (98, 67) else a[14])):
            raise ValueError(f'Two-player playback mismatch at {t}')


        if a[10] != b[10]:
            if reference or a[11] == 7 or a[10] or not b[10]:
                raise ValueError(f'Unexpected record cue at {t}')
            tails.append(t)
    return tails


def source_routes(profiles):
    for run in range(690, 696):
        floor = run in (691, 694)
        first = run in (692, 695)
        for indoor, outdoor in ((1, 0), (3, 2)):
            house = read(profiles[indoor] / f'Pa{run}.bin', 2240)
            town = read(profiles[outdoor] / f'Pa{run}.bin', 2240)
            tails = two_players(house, town, floor, first, run >= 693)
            if tails:
                print(f'R{run} pair {indoor} delayed record cue release on {len(tails)} updates')


def guide(house, town):
    # Compare the entire opening sequence, including the transition
    # from the reach to standing interaction.
    for t in range(260, len(house)):
        a, b = house[t], town[t]
        if a[13] != b[13]:
            raise ValueError(f'First-use flag differs at {t}')
        if (a[0] != b[0] or a[4:6] != b[4:6] or bool(a[7]) != bool(b[7])
                or a[8:13] != b[8:13] or a[2] != b[2]):
            raise ValueError(f'Guide input or inventory differs at {t}')
        if b[14] != (196 if a[14] == 98 else a[14]):
            raise ValueError(f'Selector action differs at {t}')


def guide_routes(folder):
    for route, source in enumerate((625, 627, 629, 631, 640, 641)):
        count = 2100 if route == 0 else 900
        house = read(folder / f'Pa{source}.bin', count)
        town = read(folder / f'Pa{678+route}.bin', 1600)
        guide(house[:len(town)], town)


def guide_restart(folder, song):
    first = read(folder / 'Pa666.bin', 1940)
    second = read(folder / 'Pa667.bin', 2300)
    original = first[0][13]
    if original & 4:
        raise ValueError('Guide was already dismissed before save')
    for run in (first, second):
        for t, row in enumerate(run):
            expected = original | 4 if run is second or t >= 386 else original
            if row[13] != expected or row[2] != EMPTY or row[8:11] != (9, 0, 0):
                raise ValueError(f'Guide flag, pocket or library changed at {t}')
            if 350 <= t <= 1500 and row[6] != 0xffffffff:
                raise ValueError(f'Lost an actor at {t}')
        if run[953][14] != 15 or run[954][14] != 6:
            raise ValueError('Failed to close the selector')
    if (first[1500][15] != song+1 or second[510][4:6] != (song, 7)
            or second[549][4:6] != (3-song, 7) or second[549][15] != 4-song):
        raise ValueError('Song selection failed after first use')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--cold', nargs=2, type=Path, metavar=('Q', 'R'))
    parser.add_argument('--guide', action='store_true', help='Compare first use and early taps')
    parser.add_argument('--table', action='store_true', help='Compare near and far tabletop players')
    args = parser.parse_args()
    if args.table:
        tabletop_models(args.profiles, 685, False)
        tabletop_models(args.profiles, 686, True)
        source_routes(args.profiles)
        print('Near and far tabletop tests passed on all 13 models')
    if args.cold:
        for folder, item, song in zip(args.cold, (0x2c46, 0x2cfe), (0, 3)):
            if args.guide:
                guide_restart(folder, song)
            repeat(read(folder / 'Pa620.bin', 1800), item, song)
            repeat(read(folder / 'Pa623.bin', 1940), item, song)
            restart(read(folder / 'Pa622.bin', 2300), item, song)
        print('Both 32-piece registration, restart and streaming checks passed')
    for i, folder in enumerate(args.profiles):
        def capture(run, count=2100):
            return read(folder / f'Pa{run}.bin', count)

        if args.guide:
            reach_routes(folder, 0x2c46 if i < 2 else 0x2cfe)
            guide_routes(folder)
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
    if args.guide:
        player_models(args.profiles)
        print('72 press durations, 24 guide comparisons and 26 player models passed')
    print('Shuffle, last-page input, registration, cancellation and stale records passed')


if __name__ == '__main__':
    main()
