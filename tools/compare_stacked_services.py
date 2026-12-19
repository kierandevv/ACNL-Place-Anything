"""Check stacked service, instrument, console and payment traces from EUR WA."""
import argparse
from pathlib import Path

from compare_eject import read
from compare_supports import INTERVAL

BASES = (0x29eb, 0x2a4b, 0x2c3e, 0x2f56, 0x29f0, 0x2c44, 0x2efd, 0x2ee3)
MIXED = (0x2c46, 0x2ca3, 0x2bed, 0x2f92)
STEREO = (0x2f92, 0x3015, 0x307d, 0x3078, 0x2d02, 0x2ca3, 0x2c46, 0x2f92)
INSTRUMENTS = (0x2bed, 0x2ed6)


def check_stack(room, town, base, top, *, menu_tick=600):
    for rows in (room, town):
        if (rows[540][0] != base or rows[540][7] != top or rows[540][11] >= 48
                or not rows[540][9] or not rows[540][10] or rows[542][4] != 159
                or rows[1004][2] != top or rows[1141][2] != base
                or rows[-1][9:11] != (0, 0)):
            raise ValueError('Attachment, reach or pickup')
    for t in range(520, INTERVAL):
        a, b = room[t], town[t]
        if (a[2] != b[2] or a[4:6] != b[4:6] or a[14:] != b[14:]
                or (a[6] == 61) != (b[6] == 61)):
            raise ValueError(f'State, clip, pocket, drawer menu or input at {t}')
        if a[6] != 61 and room[menu_tick][6] != 61 and (a[3] == 15) != (b[3] == 15):
            raise ValueError(f'Standing action at {t}')


def note(rows, expected):
    if (bool(rows[541][8]) != expected or rows[540][8] or
            rows[541][13] != (0 if expected else rows[540][13]+1)):
        raise ValueError('Wrong voice or note clock on press')
    if not expected and any(row[8] for row in rows[520:970]):
        raise ValueError('Unexpected note')


def result(room, town, base, top, front):
    if top in INSTRUMENTS:
        playable = (front or top == 0x2bed) and not (front and base in BASES[:4]
                                                      or base == 0x2f56)
        for rows in (room, town):
            note(rows, playable)
            if rows[600][6] or rows[600][3] != 6:
                raise ValueError('Unexpected instrument menu')
        return
    blocked = base == 0x2f56 and not front
    drawer = front and base in (0x29eb, 0x2c3e, 0x2f56)
    stereo = not blocked and not drawer and (top == 0x2c46 or front and base == 0x2a4b)
    menu = 61 if drawer else 98 if stereo else 0
    if room[600][6] != menu or (menu and town[600][3] != 15):
        raise ValueError('Wrong service')
    if top == 0x2ca3:
        for rows in (room, town):
            debit = not menu and not blocked
            if any(rows[520][8]-r[8] != int(debit and t >= 546)
                   for t, r in enumerate(rows[520:970], 520)):
                raise ValueError('Wrong debit')
    if top == 0x2f92 and (room[600][5] == 0) != (not menu and not blocked):
        raise ValueError('Console activation')


def compare(profiles, run):
    notes = run in (1129, 1140)
    pairs = ('AC', 'BD') if run in (1125, 1128, 1129) else ('UY', 'VZ')
    count = 16 if run in (1124, 1125) else 8
    total = 0
    for col, pair in enumerate(pairs):
        logs = [read(profiles[n]/f'Pa{run}.bin', count*INTERVAL) for n in pair]
        for j in range(count):
            if run == 1128:
                base, top = 0x2a4b, STEREO[j]
            else:
                base = BASES[2*j % 8+col]
                top = (INSTRUMENTS if notes else MIXED)[j//4]
                # Instruments have dedicated voice traces. The historical
                # Wii U/stereo clip discrepancy has four R1128 repeats.
                if not notes and (top == 0x2bed or
                                  (run == 1124 and base == 0x2a4b and top == 0x2f92)):
                    continue
            room, town = (log[j*INTERVAL:(j+1)*INTERVAL] for log in logs)
            front = run not in (1125, 1140) or base == 0x29f0
            try:
                check_stack(room, town, base, top)
                result(room, town, base, top, front)
            except ValueError as exc:
                raise ValueError(f'R{run} {pair} {top:04X} on {base:04X}: {exc}') from exc
            total += 1
    print(f'R{run} passed {total} paired trials')


def rear(profiles, run):
    lower = (0x2efd, 0x2c44, 0x2ee3, 0x2f56)
    upper = (0x2ed6, 0x2bf4, 0x2c28, 0x2c2a, 0x2c32, 0x2c48, 0x2e08, 0x3015)
    for col, pair in enumerate(('UY', 'VZ')):
        logs = [read(profiles[n]/f'Pa{run}.bin', 16*INTERVAL) for n in pair]
        for j in range(16):
            base, top = lower[2*j % 4+col], upper[j//2]
            room, town = (log[j*INTERVAL:(j+1)*INTERVAL] for log in logs)
            try:
                check_stack(room, town, base, top)
                end = 545 if run == 1138 else 570
                if any(r[15] != int(t < end) for t, r in enumerate(room[540:575], 540)):
                    raise ValueError('Missing A input')
                start = 541 if top == 0x2ed6 else 546 if run == 1138 else None
                if base == 0x2f56:
                    start = None
                change = next((t for t in range(540, 700) if room[t][14] != room[539][14]), None)
                if change != start or room[600][3] != 6 or room[600][6]:
                    raise ValueError(f'Unexpected switch at {change}')
            except ValueError as exc:
                raise ValueError(f'R{run} {pair} {top:04X} on {base:04X}: {exc}') from exc
    print(f'R{run} passed 32 rear approaches')


def contact(profiles):
    bases = (0x2efd, 0x2c44, 0x2ee3, 0x2f56, 0x29f0, 0x2a4b, 0x2c3e, 0x2a6a)
    controls = (0x2bb7, 0x2c24, 0x2ba3, 0x2c58, 0x2d42, 0x3085, 0x2d56, 0x2bed)
    for run, pairs in ((1141, ('AC', 'BD')), (1144, ('UY', 'VZ'))):
        total = 0
        for col, pair in enumerate(pairs):
            logs = [read(profiles[n]/f'Pa{run}.bin', 16*INTERVAL) for n in pair]
            for j in range(16):
                if run == 1141:
                    base, top = bases[2*(j % 2)+col], controls[j//2]
                    if top == 0x3085:
                        continue  # Replaced by R1144.
                else:
                    base, top = bases[2*(j % 4)+col], (0x3085, 0x308c)[(j//4) % 2]
                room, town = (log[j*INTERVAL:(j+1)*INTERVAL] for log in logs)
                try:
                    check_stack(room, town, base, top)
                    if base in bases[:3]:
                        if (room[546][14] != room[540][14]) != (run == 1144):
                            raise ValueError('Wrong switch target')
                    if run == 1144 and base in (0x2f56, 0x2a4b, 0x2c3e):
                        menu = 98 if base == 0x2a4b else 61
                        if room[600][6] != (menu if j < 8 else 0):
                            raise ValueError('Wrong menu')
                except ValueError as exc:
                    raise ValueError(f'R{run} {pair} {top:04X} on {base:04X}: {exc}') from exc
                total += 1
        print(f'R{run} passed {total} paired trials')


def rapid_stack(room, town, base, top, front):
    check_stack(room, town, base, top, menu_tick=700)
    menu_base = front and base in BASES[:4]
    playable = not menu_base and base != 0x2f56 and (front or top == 0x2bed)
    for tick in range(540, 970):
        block, d = divmod(tick-540, 60)
        press = block < 6 and d < 40 and d % (block+2) < (1 if block < 2 else 2)
        if room[tick][15] != (1 if press else 2 if 910 <= tick < 945 and tick % 24 < 4 else 0):
            raise ValueError(f'Wrong rapid input at {tick}')
        onset = playable and press and not room[tick-1][15]
        for rows in (room, town):
            current, after = rows[tick], rows[tick+1]
            if not current[9] or not current[10] or current[12] != 2:
                raise ValueError(f'Missing tabletop actor at {tick}')
            if onset:
                if not after[8] or after[8] == current[8] or after[13]:
                    raise ValueError(f'Missing tabletop note at {tick}')
            elif after[13] != current[13]+1 or (not playable and after[8]):
                raise ValueError(f'Unexpected tabletop note at {tick}')
    if menu_base:
        opening = {0x29eb: 677, 0x2a4b: 668, 0x2c3e: 683, 0x2f56: 683}[base]
        menu = 98 if base == 0x2a4b else 61
        if next((t for t in range(540, 970) if room[t][6] == menu), None) != opening:
            raise ValueError('Wrong menu handoff')
        if town[665][3] != 15:
            raise ValueError('Missing standing action')
    elif any(row[6] or row[3] == 15 for rows in (room, town) for row in rows[540:970]):
        raise ValueError('Unexpected menu')


def rapid(profiles, run, rear):
    for col, pair in enumerate(('AC', 'BD')):
        logs = [read(profiles[n]/f'Pa{run}.bin', 8*INTERVAL) for n in pair]
        for j in range(8):
            base, top = BASES[2*j % 8+col], INSTRUMENTS[j//4]
            room, town = (log[j*INTERVAL:(j+1)*INTERVAL] for log in logs)
            try:
                rapid_stack(room, town, base, top, not rear or base == 0x29f0)
            except ValueError as exc:
                raise ValueError(f'R{run} {pair} {top:04X} on {base:04X}: {exc}') from exc
    print(f'R{run} passed 16 rapid tabletop trials')


def selector_keys(profiles, run):
    for col, pair in enumerate(('AC', 'BD')):
        logs = [read(profiles[n]/f'Pa{run}.bin', 6*INTERVAL) for n in pair]
        for j in range(6):
            room, town = (log[j*INTERVAL:(j+1)*INTERVAL] for log in logs)
            stacked, command = j < 3, j % 3
            if room[600][6] != 98 or town[600][3] != 15:
                raise ValueError('Missing music selector')
            for rows in (room, town):
                if rows[540][0] != 0x2a4b or not rows[540][10] or bool(rows[540][9]) != stacked:
                    raise ValueError('Incorrect selector setup')
                if (stacked and rows[1004][2] != INSTRUMENTS[col]) or rows[1141][2] != 0x2a4b:
                    raise ValueError('Selector pickup failed')
                # Shuffle picks independently. Keep the chosen song through A.
                song = rows[676][13]
                if command == 2 and song >= 5:
                    raise ValueError('Expected Shuffle to choose a registered song')
                for t in range(660, 910):
                    held = (1, 1024, 0)[command] if t < 665 else int(command == 2 and 740 <= t < 745)
                    touch = 160+(20 << 16) if command == 2 and t < 665 else 0
                    phase = 0
                    if command == 2 and t >= 676:
                        phase = 3 if t == 676 else 4 if t < 694 else 5
                    if rows[t][7] != touch or rows[t][15] != held:
                        raise ValueError(f'Incorrect controller input at {t}')
                    if (rows[t][14] != phase or bool(rows[t][8]) != (command == 2 and t >= 693)
                            or rows[t][13] != (song if phase else 0xffffffff)):
                        raise ValueError(f'Unexpected song or playback at {pair} trial {j} update {t}')
    print(f'R{run} passed 12 selector controls')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    args = parser.parse_args()
    profiles = dict(zip('ABCDUVYZ', args.profiles))
    for run in (1124, 1125, 1128, 1129, 1140):
        compare(profiles, run)
    for run in (1138, 1139):
        rear(profiles, run)
    contact(profiles)
    rapid(profiles, 1817, True)
    rapid(profiles, 1818, False)
    selector_keys(profiles, 1819)


if __name__ == '__main__':
    main()
