"""Audit model-specific audio against EUR Welcome amiibo indoor captures."""
import argparse
from pathlib import Path

from catalog import STEREO_CYCLES
from compare_display import ROW
from compare_drag import value


def load(path, items, span):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != len(items)*span:
        raise ValueError(f'Incomplete capture {path}')
    for index, item in enumerate(items):
        cycle = rows[index*span:(index+1)*span]
        if any(row[:2] != (item, t) for t, row in enumerate(cycle)):
            raise ValueError(f'Unexpected item or update for {item:04X}')
        yield cycle


def record_noise(kind):
    if kind in (242, 254, 264):
        return 0x1000867
    if kind in (244, 252, 253):
        return 0x1000868
    if kind in (257, 258, 259, 267):
        return 0x1000869
    return 0


def players(files, table):
    for i, path in enumerate(files):
        items = STEREO_CYCLES[i//2] + ((0x2a5e,) if i < 2 else (0x2c46,))
        for item, rows in zip(items, load(path, items, 680)):
            pos = (item-0x2000)*30 + 8
            kind = int.from_bytes(table[pos:pos+2], 'little')
            cue = record_noise(kind)
            for row in rows[297:540]:
                if (row[5] != 7 or not row[7] or not row[8] or row[9] >> 16 != kind
                        or row[10] != cue or row[15] != cue or bool(row[11]) != bool(cue)
                        or row[12]):
                    raise ValueError(f'{item:04X} wrong record sound at {row[1]} in {path}')
            if rows[-1][2] != item:
                raise ValueError(f'{item:04X} missing pickup')
    print('26 source types and 11 record loops matched in both scenes')


def effects(files):
    cues = {0x2c7e: (0x95f, 0x879), 0x2faa: (0x95f, 0x879),
            0x2e61: (0x874, 0x873), 0x302e: (0x9d5, 0x9d4)}
    for path in files:
        for rows in load(path, cues, 800):
            item = rows[0][0]
            if rows[-1][2] != item:
                raise ValueError(f'{item:04X} missing pickup')
            for start, cue in zip((278, 468), cues[item]):
                window = rows[start:start+120]
                live = sum(bool(row[12]) for row in window)
                expected = {0x95f: 7, 0x874: 7, 0x9d5: 7, 0x879: 36, 0x873: 27, 0x9d4: 28}
                if (rows[start-1][12] or abs(live-expected[cue]) > 1 or
                        any(row[12] != 0x1000000+cue for row in window[:live])):
                    raise ValueError(f'{item:04X} unexpected sound at {start} in {path}')
    print('32 switch events matched with at most one update of duration variation')


def selector(files):
    for i in (0, 2):
        item = 0x2c46 if i == 0 else 0x2cfe
        cue = 0x1000867 if i == 0 else 0x1000869
        town, house = [next(load(f, [item], 1900)) for f in files[i:i+2]]
        for t in range(720, 1600):
            a, b = town[t], house[t]
            if a[5:7] != b[5:7] or a[14:] != b[14:]:
                raise ValueError(f'{item:04X} playback, player action or loop at {t}')
            if a[15] and abs(value(a[4])-value(b[4])) > .0001:
                raise ValueError(f'{item:04X} record loop volume at {t}')
        for start, stop in ((754, 938), (1160, 1338)):
            if any(r[15] != cue for r in town[start:stop]):
                raise ValueError(f'{item:04X} missing live cue at {start}')
        for t in (940, 1340):
            if town[t][9] != town[719][9]:
                raise ValueError(f'{item:04X} height flag not restored at {t}')
        if town[1548][14] != 15 or town[1549][14] != 6:
            raise ValueError(f'{item:04X} close timing')
    print('Two menu pairs matched through track selection, stop, second selection and close')


def switch(files):
    for i in (0, 2):
        item = 0x2c46 if i == 0 else 0x2cfe
        town, house = [next(load(f, [item], 1900)) for f in files[i:i+2]]
        if [house[t][4] for t in (800, 1000, 1200, 1400)] != [0, 3, 0xffffffff, 3]:
            raise ValueError('Missing song change, stop or restart')
        for t in range(720, 1800):
            for col in (2, 4, 5, 15):
                if town[t][col] != house[t][col]:
                    raise ValueError(f'{item:04X} field {col} at {t}')
        if town[1721][2] != item or town[1799][7]:
            raise ValueError('Pickup did not finish')
    print('Song change, stop, restart and pickup matched through both menus')


def transfer(files):
    for path, (first, second) in zip(files, ((0x2c46, 0x2a5e), (0x2a5e, 0x2cfe),
                                             (0x2c46, 0x2cfe), (0x2c46, 0x2adb))):
        rows = list(ROW.iter_unpack(path.read_bytes()))
        if len(rows) != 1800 or any(row[1] != i for i, row in enumerate(rows)):
            raise ValueError('Incomplete handoff trace')
        handle = rows[596][7]
        kinds = {0x2c46: 242, 0x2a5e: 249, 0x2cfe: 258, 0x2adb: 252}
        for t in range(597, 1461):
            row = rows[t]
            kind = kinds[first if t < 921 else second]
            cue = record_noise(kind)
            active = [row[h+2] for h in (11, 12) if row[h]]
            if (not handle or row[7] != handle or row[5] != 7 or row[9] >> 16 != kind
                    or row[10] != cue or active != ([cue] if cue else [])):
                raise ValueError(f'Unexpected handle, kind or active cue at {t} in {path}')
        if rows[921][2] != first or rows[1461][2] != second or rows[-1][7]:
            raise ValueError('Missing pickup or final stop')
    print('Four continuous handoffs including secondary voice changes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('players', 'effects', 'selector', 'switch', 'transfer'))
    parser.add_argument('files', type=Path, nargs=4, help='A B C D files for one trial')
    parser.add_argument('--catalog', type=Path)
    args = parser.parse_args()
    if args.mode == 'players':
        if not args.catalog:
            parser.error('players requires --catalog Item.bin')
        players(args.files, args.catalog.read_bytes())
    elif args.mode == 'effects':
        effects(args.files)
    elif args.mode == 'selector':
        selector(args.files)
    elif args.mode == 'switch':
        switch(args.files)
    else:
        transfer(args.files)
