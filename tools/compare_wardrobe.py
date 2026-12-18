"""Check loaded-table withdrawals through the EUR WA wardrobe in R522–525 and R527–528."""
import argparse
from pathlib import Path
import struct

from check_layout import check_buildings, decode, fingerprint, supports
from check_recovery import inventories
from compare_turn_pickup import read

EMPTY = 0x7ffe
ALL = 0xffffffff


def check_save(before, garden, directory, shelf, removed, stereo):
    seed = (before / 'garden_plus.dat').read_bytes()
    saved = garden.read_bytes()
    key = fingerprint(seed[0x5646:0x5646+44])
    if fingerprint(saved[0x5646:0x5646+44]) != key:
        raise ValueError('Different resident')
    check_buildings(seed)
    check_buildings(saved)
    expected = inventories(seed)
    actual = inventories(saved)
    child = 0x2c4c if stereo else 0x2f28
    item = 0x29f0 if shelf == 2 else child
    for name, slot, source, dest in [('pockets', 12, EMPTY, item), ('dresser', shelf, item, EMPTY)]:
        region = f'Player 1 {name}'
        buf = bytearray(expected[region])
        if struct.unpack_from('<I', buf, 4*slot)[0] != source:
            raise ValueError(f'Unexpected starting {region}')
        struct.pack_into('<I', buf, 4*slot, dest)
        expected[region] = bytes(buf)
    if actual != expected:
        raise ValueError('Inventory changed beyond the requested transfer')

    original = (before / f'Outdoor-{key:08X}-0.bin').read_bytes()
    if original != (directory / f'Outdoor-{key:08X}-0.bin').read_bytes():
        raise ValueError('Previous generation overwritten')
    latest = (directory / f'Outdoor-{key:08X}-1.bin').read_bytes()
    gen, old = decode(original, key, 0)
    new_gen, records = decode(latest, key, 1)
    if (gen != 14 or new_gen != 15 or len(old) != 32 or len(records) != 32-len(removed)
            or supports(original) != {8: 2, 163: 2}
            or supports(latest) != ({} if shelf == 2 else {163: 2})):
        raise ValueError('Unexpected generation, count or support links')
    entries = bytearray(original[12:-4])
    if stereo:
        if old[8][0] != child or old[8][5] != 1 or old[4][0] != 0x2a5e or old[4][5]:
            raise ValueError('Unexpected stereo fixture')
        entries[4*10+6] |= 0x10  # Registered track one moves to the robo stereo.
    for index in removed:
        entries[10*index:10*index+10] = bytes(10)
    if entries != latest[12:-4]:
        raise ValueError('Wrong placement removed or surviving record changed')
    for slot, record in records.items():
        if struct.unpack_from('<I', actual['Player 1 dresser'], 4*slot)[0] != record[0]:
            raise ValueError(f'Missing dresser backing at {slot}')


def check_frames(rows, trial, shelf, mask):
    cold = trial == 525
    undo = trial == 523
    full = mask if cold else ALL
    after = ALL if undo else mask
    for t, row in enumerate(rows[:1600]):
        if row[0] != row[6].bit_count():
            raise ValueError(f'Actor count mismatch at {t}')
        if not 340 <= t < 1600:
            continue
        if row[5] != (0x3d if 414 <= t < 837 else 0):
            raise ValueError(f'Unexpected menu at {t}')
        withdrawn = (t < 635 if cold else t >= 635 and (not undo or t < 755))
        pocket, table, tv = EMPTY, 0x29f0, 0x2f28
        if withdrawn:
            if shelf == 2:
                pocket, table = table, EMPTY
            else:
                pocket, tv = tv, EMPTY
        if (row[2], row[7], row[8], row[9], row[14]) != (pocket, table, tv, 0x2ba3, 0x2a44):
            raise ValueError(f'Wrong wardrobe or pocket contents at {t}')
        if t < 837:
            expected = full
        elif t < 1060 or t >= 1440:
            expected = after
        elif 1190 <= t < 1300:
            expected = 0
        else:
            if row[6] & ~after:
                raise ValueError(f'Detached display returned at {t}')
            continue
        if row[6] != expected:
            raise ValueError(f'Wrong active displays at {t}')
    if trial == 524 and (rows[1600][15] != 8 or rows[1602][3] != 15):
        raise ValueError('Missing save action')


def check_music(rows, cold, shelf, mask):
    # Column 9 is the one-based owner record, 12 the native actor index.
    first, away, back = (340, 650, 950) if cold else (340, 1190, 1440)
    handle = rows[first][10]
    for t in range(first, 1100 if cold else 1600):
        row = rows[t]
        original = not cold and t < 837
        if row[13:15] != ((0, 1) if original else (1, 0)):
            raise ValueError(f'Wrong saved song owner at {t}')
        if not cold and row[5] != (0x3d if 414 <= t < 837 else 0):
            raise ValueError(f'Wrong wardrobe state at {t}')
        expected = 0x29f0 if shelf == 2 else 0x2c4c
        if row[2] != (EMPTY if not cold and t < 635 else expected):
            raise ValueError(f'Wrong pocket at {t}')
        if away <= t < (790 if cold else 1300):
            if row[6] or row[9:12] != (0, 0, 0):
                raise ValueError(f'Playback still live outside range at {t}')
        if (490 if cold else 1060) <= t < back:
            continue
        if (row[6] != (ALL if original else mask) or row[9] != (9 if original else 5)
                or not row[10] or row[11] != 7 or row[12] >= 38):
            raise ValueError(f'Unexpected playback at {t}')
        if not cold and t < away and row[12] != (2 if original else 5):
            raise ValueError(f'Native source did not follow the handoff at {t}')
        if t < away and row[10] != handle:
            raise ValueError(f'Sequence restarted during transfer at {t}')
    if not cold and (rows[1600][15] != 8 or rows[1602][3] != 15):
        raise ValueError('Missing save action')


def verify(before, garden, directory, child, stereo):
    shelf, removed = (8, (8,)) if child else (2, (2, 3, 8))
    check_save(before, garden, directory, shelf, removed, stereo)
    mask = ALL ^ sum(1 << index for index in removed)
    if stereo:
        check_music(read(directory / 'Pa527.bin', 1840), False, shelf, mask)
        check_music(read(directory / 'Pa528.bin', 1100), True, shelf, mask)
        return
    for trial in range(522, 526):
        rows = read(directory / f'Pa{trial}.bin', 1840 if trial == 524 else 1600)
        check_frames(rows, trial, shelf, mask)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('garden', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--child', action='store_true', help='Withdraw the child instead of the table')
    parser.add_argument('--stereo', action='store_true', help='Check music transfer instead of TV')
    verify(**vars(parser.parse_args()))
    print('Wardrobe transfer, distance, save and cold return verified')
