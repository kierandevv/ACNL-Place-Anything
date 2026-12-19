"""Inspect repeated native saves inside the house and subsequent recovery in town."""
from pathlib import Path
import struct
import sys

from check_layout import check_town, check_buildings, resident_key, pending_candidate, decode
from check_pickup_interruptions import (KEY, PREFIX, EMPTY, ROW, layout, layout_files,
                                        inventories, snapshots, check_actors, guarded_files, fingerprint)


def compare(root, run):
    for n, lab in enumerate('ABCDUVYZ'):
        source = root/f'mount2136{lab}/post'
        post = root/f'mount{run}{lab}/post'
        prior = (source/'garden_plus.dat').read_bytes()
        data = (post/'garden_plus.dat').read_bytes()
        check_town(data)
        check_buildings(data)
        saves = 1+n%4//2
        if (resident_key(data, 1) != KEY or
                int.from_bytes(data[:4], 'little') != int.from_bytes(prior[:4], 'little')+1+saves):
            raise ValueError(f'Wrong resident or save count {lab}')
        inv = inventories(prior)
        pockets = bytearray(inv['Player 1 pockets'])
        for slot in range(saves):
            if struct.unpack_from('<I', pockets, 4*slot)[0] != EMPTY:
                raise ValueError('Occupied pocket')
            struct.pack_into('<I', pockets, 4*slot, 0x2bc7)
        inv['Player 1 pockets'] = bytes(pockets)
        if inventories(data) != inv:
            raise ValueError(f'Inventory mismatch {lab}')
        path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(path.read_bytes()))
        play = [r for r in rows if r[3] != 0xffffffff]
        if (len(rows) != 4200 or rows[-1][2] != (94 if n%2 else 3)
                or any(r[:2] != (n, t) for t, r in enumerate(rows))
                or any(r[2:4] != (3, t) for t, r in enumerate(play))
                or not any(r[2] == 0 and r[5] == KEY and r[7] == 42 for r in rows)):
            raise ValueError(f'Unexpected room sequence {lab}')
        if (play[0][5:9] != (0, KEY, 0, 42)
                or (saves == 2 and play[900][6] != (0 if run == 2177 else KEY))):
            raise ValueError(f'Unexpected unloaded layout identity {lab}')
        for i in range(saves):
            quit_game = n%2 and i == saves-1
            if [play[900*i+t][4] for t in (220, 328, 390, 428)] != [8, 1, 0 if quit_game else 128, 1]:
                raise ValueError(f'Unexpected input {lab}')
        files = layout_files(post)
        expected = layout_files(source)
        name = f'{PREFIX}.pending'
        journal = files.pop(name)
        original = expected.pop(name)
        if files != expected or journal[:1816] != original[:1816]:
            raise ValueError(f'Layout changed {lab}')
        stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
        candidate = pending_candidate(journal, KEY, stamp, inv['Player 1 dresser'], 41)
        if run == 2177 and saves == 2:
            if candidate or journal == original:
                raise ValueError('Expected the first save only to refresh the journal')
        elif not candidate or candidate[:2] != (42, layout(n, 1)):
            raise ValueError(f'Journal is stale {lab}')
    print(f'R{run} checked eight house visits and twelve native saves')


def restart(root, source, run):
    for n, lab in enumerate('ABCDUVYZ'):
        prior = root/f'mount{source}{lab}/post'
        original = layout_files(prior)
        latest = f'{PREFIX}-0.bin'
        damaged = original.copy()
        slot = bytearray(original[latest])
        slot[-1] ^= 1
        damaged[latest] = bytes(slot)
        fixture = root/f'damaged{source}{lab}'
        native = (prior/'garden_plus.dat').read_bytes()
        if layout_files(fixture) != damaged or (fixture/'garden_plus.dat').read_bytes() != native:
            raise ValueError(f'Unexpected damage fixture {lab}')
        fallback = (source == 2177 and n%4 >= 2) or (source == 2182 and n%2 == 1)
        generation, records = decode(original[f'{PREFIX}-{int(fallback)}.bin'], KEY, int(fallback))
        play, post, data = snapshots(root, lab, run)
        check_actors(play, n, 3, records, mask=3 if n%4 >= 2 else 1)
        # Boot advances the native counter. Quit also clears a player flag
        # that the next session sets again, changing the first player CRC.
        if (int.from_bytes(data[:4], 'little') != int.from_bytes(native[:4], 'little')+1
                or data[0x6c28:0x6c2c] != native[0x6c28:0x6c2c]
                or inventories(data) != inventories(native)):
            raise ValueError(f'Unexpected native change R{run} {lab}')
        if (play[250][7] != generation or generation != (41 if fallback else 42)
                or layout_files(post) != (damaged if fallback else original)):
            raise ValueError(f'Unexpected recovery R{run} {lab}')
    print(f'R{run} verified eight cold boots after damage')


def startup(root):
    for n, lab in enumerate('ABCDUVYZ'):
        prior = root/f'mount2178{lab}/post'
        original = layout_files(prior)
        seed = root/f'start2186{lab}'
        expected = prior if n < 4 else root/f'damaged2178{lab}'
        native = (prior/'garden_plus.dat').read_bytes()
        if (layout_files(seed) != layout_files(expected)
                or (seed/'garden_plus.dat').read_bytes() != native):
            raise ValueError(f'Unexpected startup fixture {lab}')
        play, post, data = snapshots(root, lab, 2186)
        records = layout(n, 1)
        if lab == 'A':
            # Preserve the late table observation around the second position reset.
            for word, first in ((56, 281), (8, 282), (14, 283)):
                if next(t for t, row in enumerate(play) if row[word]) != first:
                    raise ValueError('Unexpected delayed restore sequence')
            # The last child binds to the table one update after creation.
            check_actors(play[34:], n, 3, records, mask=1)
        else:
            check_actors(play, n, 3, records, mask=3 if n%4 >= 2 else 1)
        files = layout_files(post)
        name = f'{PREFIX}.pending'
        journal = files.pop(name)
        previous = original.pop(name)
        stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
        inv = inventories(data)
        candidate = pending_candidate(journal, KEY, stamp, inv['Player 1 dresser'], 41)
        if (not candidate or candidate[:2] != (42, records) or play[250][7] != 42
                or files != original or journal[:1816] != previous[:1816]
                or (journal != previous) != bool(n%2)
                or int.from_bytes(data[:4], 'little') != int.from_bytes(native[:4], 'little')+1
                or data[0x6c28:0x6c2c] != native[0x6c28:0x6c2c] or inv != inventories(native)):
            raise ValueError(f'Wrong startup recovery {lab}')
    print('Four intact and four repaired layouts retained current recovery checksums')


def unmatched(files, lab):
    # Repeat the intact A case and vary only the recovery copy elsewhere.
    if lab == 'A':
        return files
    if lab in 'BD':
        result = files.copy()
        name = f'{PREFIX}.pending'
        buf = bytearray(files[name])
        buf[1816 if lab == 'B' else 1820] ^= 1
        struct.pack_into('<I', buf, 1824, fingerprint(buf[:1824]))
        result[name] = bytes(buf)
        return result
    return guarded_files(files, lab)


def guard_startup(root):
    for n, lab in enumerate('ABCDUVYZ'):
        prior = root/f'mount2178{lab}/post'
        native = (prior/'garden_plus.dat').read_bytes()
        seed = root/f'start2188{lab}'
        expected = unmatched(layout_files(prior), lab)
        play, post, data = snapshots(root, lab, 2188)
        if (layout_files(seed) != expected or layout_files(post) != expected
                or (seed/'garden_plus.dat').read_bytes() != native
                or inventories(data) != inventories(native) or play[250][7] != 42
                or (data[0xa0:0xa4] != native[0xa0:0xa4]) != bool(n%2)):
            raise ValueError(f'Ineligible startup refresh {lab}')
        check_actors(play, n, 3, layout(n, 1), mask=3 if n%4 >= 2 else 1)
    print('One intact repeat and seven mismatched journals unchanged')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for source, run in ((2177, 2181), (2178, 2182)):
        compare(root, source)
        restart(root, source, run)
    restart(root, 2182, 2183)
    startup(root)
    restart(root, 2186, 2187)
    guard_startup(root)
