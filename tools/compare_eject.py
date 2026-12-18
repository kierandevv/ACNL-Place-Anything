"""Compare EUR WA record transfers and playback across indoor and outdoor menus."""
import argparse
from pathlib import Path

from compare_display import ROW


def read(path, count):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != count or any(row[1] != i for i, row in enumerate(rows)):
        raise ValueError(f'Incomplete trace in {path}')
    return rows


def pair(house, town, song, stopped, confirmed):
    item = 0x2c46 if song == 0 else 0x2cfe
    transfer = 1349 if stopped else 1149
    pocket = 2 if stopped else 12
    free = 3 if stopped else int(confirmed)
    for tick in range(720, 1800):
        a, b = house[tick], town[tick]
        # The actual menu ID, actor slot and handle address are scene-specific.
        for col in (0, 2, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15):
            if a[col] != b[col]:
                raise ValueError(f'{item:04X} difference at {tick} in field {col}')
        moved = confirmed and tick >= transfer
        disc = (pocket << 24) | (0x212b + song) if moved else 0
        library = 9 ^ (1 << song) if moved else 9
        if b[0] != item or b[8:13] != (library, 0, 0, free-int(moved), disc):
            raise ValueError(f'{item:04X} invalid inventory or library at {tick}')
    if town[800][5] != 7 or town[800][4] != song:
        raise ValueError('No initial playback')
    if town[1700][5] != (0 if confirmed or stopped else 7):
        raise ValueError('Unexpected playback after ejection')


def cold_boot(folder, song):
    item = 0x2c46 if song == 0 else 0x2cfe
    record = 0x212b + song
    library = 9 ^ (1 << song)
    # The save-and-quit route ends input polling before returning to town.
    before = read(folder / 'Pa605.bin', 1340)
    after = read(folder / 'Pa606.bin', 1800)
    if before[250][5] != 7 or before[250][4] != song or before[250][8] != 9:
        raise ValueError('Missing playback before save')
    if before[668][2] != 0x7ffe or before[669][2] != record or before[669][8] != library:
        raise ValueError('Ejection did not transfer on confirmation')
    for t, row in enumerate(after):
        if row[5] or row[7] or row[13] != item or row[15]:
            raise ValueError(f'Lost stereo or unexpected music at {t}')
        registered = t >= 1096
        if row[2] != (0x7ffe if registered else record) or row[8] != (9 if registered else library):
            raise ValueError(f'Cold boot or registration failed at {t}')
    if after[350][6] != 0xffffffff or after[900][3] != 11:
        raise ValueError('Expected 32 active slots and the registration picker')


def buttons(folder, profile, run=607):
    rows = read(folder / f'Pa{run}.bin', 1900)
    # R607 used the former fixed delay. R801 starts counting on A press.
    transfer = {607: 1149, 801: 1144}[run]
    # A cancels, B holds confirm, C removes the final registered track,
    # D fills the only free slot while the confirmation is in flight.
    for tick in range(920, 1700):
        row = rows[tick]
        done = tick >= transfer
        pocket = 0x7ffe
        bits = (9, 0, 0)
        if profile == 1 and done:
            pocket, bits = 0x212b, (8, 0, 0)
        if profile == 2:
            pocket = 0x2185 if done else 0x7ffe
            bits = (0, 0, 0 if done else 1 << 26)
        if profile == 3 and tick >= 1130:
            pocket = 0x2a28
        if row[2] != pocket or row[8:11] != bits or row[11] != int(pocket == 0x7ffe):
            raise ValueError(f'Unexpected record movement at {tick} in {folder}')
        if profile in (0, 3) and row[5] != 7:
            raise ValueError('Cancelled or refused removal stopped playback')


def touch_pair(house, town, control, profile):
    # Profiles A, B, C, D use a long hold, short tap, drag back and
    # drag away. Only the last profile leaves the original target.
    away = profile == 3
    transfer = {
        'add': None if away else 1166,
        'cancel': 1229 if away else None,
        'remove': (994, 925, 994, 1229)[profile],
        'eject': None if away else 929,
    }[control]
    for t in range(350, 2200):
        a, b = house[t], town[t]
        if (a[0] != b[0] or a[2] != b[2] or a[4:6] != b[4:6]
                or bool(a[7]) != bool(b[7]) or a[8:] != b[8:]):
            raise ValueError(f'{control} indoor difference at {t}')
        moved = transfer is not None and t >= transfer
        if control == 'add':
            item = 0x7ffe if moved else 0x212c
            library = 11 if moved else 9
        else:
            item = 0x212b if moved else 0x7ffe
            library = 8 if moved else 9
        disc = 0 if item == 0x7ffe else (12 << 24) | item
        if b[2] != item or b[8:13] != (library, 0, 0, int(not disc), disc):
            raise ValueError(f'{control} wrong pocket or library at {t}')
    if town[500][4:6] != (0, 7) or town[1524][14] != 6:
        raise ValueError(f'{control} missing playback or close')
    if control == 'add':
        first = (731, 662, 731, None)[profile]
        for t in range(660, 1166):
            if (town[t][3] == 11) != (first is not None and t >= first):
                raise ValueError(f'Unexpected registration picker at {t}')


def touch_routes(folder, profile):
    for control, inside, outside in (('add', 711, 714), ('cancel', 719, 715),
                                     ('remove', 713, 716), ('eject', 721, 717)):
        house = read(folder / f'Pa{inside}.bin', 2200)
        town = read(folder / f'Pa{outside}.bin', 2200)
        touch_pair(house, town, control, profile)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--cold', nargs=2, type=Path, help='Q R Vapecord folders')
    parser.add_argument('--touch', action='store_true', help='Compare stylus holds, slides and release')
    args = parser.parse_args()
    if args.touch:
        for i, folder in enumerate(args.profiles):
            touch_routes(folder, i)
        print('16 paired Add, Eject, Remove and Cancel gestures matched')
    for i, folder in enumerate(args.profiles):
        buttons(folder, i)
        for stopped in (False, True):
            house = read(folder / f'Pa{601+stopped}.bin', 1900)
            town = read(folder / f'Pa{603+stopped}.bin', 1900)
            pair(house, town, 3 if i >= 2 else 0, stopped, bool(i % 2))
    print('Four controller and changed-pocket checks passed')
    if args.cold:
        for folder, song in zip(args.cold, (0, 3)):
            cold_boot(folder, song)
        print('Both cold boots and repeat registrations matched')
    print('Eight paired removal, cancellation and full-pocket paths matched')


if __name__ == '__main__':
    main()
