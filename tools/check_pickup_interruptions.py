"""Compare full and changing pocket sets around a delayed tabletop pickup."""
from pathlib import Path
import sys
import struct

from check_table_power import actor, layout, check_save
from check_floor_poses import ROW
from check_layout import check_town, check_buildings, resident_key, pending_candidate, fingerprint
from check_cold_slides import KEY, PREFIX, EMPTY

from check_recovery import inventories
from check_wide_supports import capture, check_files, phase, xyz


def inventory(row):
    masks = (row[8] & 65535, row[8] >> 16, row[30], row[31])
    if (sum(m.bit_count() for m in masks) != 16 or
            masks[0] | masks[1] | masks[2] | masks[3] != 65535):
        raise ValueError('Untracked item or overlapping slots')
    return masks


def check(rows, case, outside, interrupt=False):
    holes = 0x1002 if interrupt else (0, 0x1002, 0x1000, 0x1000)[case]
    retry = case < 3 if interrupt else case == 0 or (case == 3 and outside)
    tv_at = 1004 if retry else 704
    base_at = 1141 if retry else 1001
    wanted_tv = wanted_table = 0
    base, child = rows[620][10], rows[620][18]
    if not base or not child or base == child:
        raise ValueError('Missing table or TV')
    for t in range(620, 1240):
        r = rows[t]
        filler, empty, table, tv = inventory(r)
        if t == 702 and not interrupt:
            if case == 1:
                holes &= ~2
            if case == 2:
                holes |= 2
            if case == 3 and outside:
                holes = 0
        if t in (980, 1100):
            holes |= 1 << (5 if t == 980 else 9)
        if t == tv_at:
            wanted_tv = holes & -holes
        if t == base_at:
            available = holes ^ wanted_tv
            wanted_table = available & -available
        expected = (65535 ^ holes, holes ^ wanted_tv ^ wanted_table, wanted_table, wanted_tv)
        if (filler, empty, table, tv) != expected:
            raise ValueError(f'Unexpected inventory at {t}')
        for start, obj, transfer in ((10, base, base_at), (18, child, tv_at)):
            state = phase(t, transfer)
            if r[start] != (obj if state is not None else 0) or r[start+4] != (state or 0):
                raise ValueError(f'Actor changed at {t}')
        if t < tv_at and (r[20] != r[11] or not r[21] or xyz(r, 23) != xyz(rows[620], 23)):
            raise ValueError(f'Attachment or power changed at {t}')
        if not interrupt and case == 0 and (r[6] == 41) != (701 <= t < 814):
            raise ValueError(f'Full-pocket message at {t}')
        pickup = 700 <= t < 705 or 1000 <= t < 1005 or retry and 1140 <= t < 1145
        cancel = 778 <= t < 936 and (t-778)%24 < 4
        if r[4] != (2048 if pickup else 2 if cancel else 0):
            raise ValueError(f'Unexpected pickup input at {t}')
        if interrupt:
            if retry and t == 701+case and (r[6] != 196 or r[26:30] != (65536+166, 159, 1, 0)):
                raise ValueError('Pickup was not interrupted with another clip')
            if retry and 704 <= t < 1000 and r[28]:
                raise ValueError('Pending transfer or pocket sound after cancellation')
            if t == tv_at and (r[5], r[28:30]) != (166, (2, 4)):
                raise ValueError('Missing successful pickup cue')


def check_actors(play, n, step, records, *, mask=None):
    full = mask if mask is not None else (0xffff if n < 4 else 0xefff)
    for t in range(250, 620):
        row = play[t]
        expected = full
        if step == 0:
            if t < 290:
                expected = 0
            elif n in (2, 3) and t < 320+n:
                expected = 0xefff
            if row[63] & 2 or (t >= 324 and row[63]):
                raise ValueError(f'Pickup still armed after failure at {t}')
            if n < 2 and (row[6] == 41) != (321 <= t < 434):
                raise ValueError(f'Wrong refusal at {t}')
            if n in (2, 3) and 322 <= t < 352 and row[5] != 166:
                raise ValueError('Missing pickup attempt')
            if n >= 4 and t == min(317+n, 323) and row[61:64] != (1, 159, 1):
                raise ValueError('No clip replacement')
        elif step == 1:
            if 290 <= t < 324:
                expected &= ~(1 << n)
            if (row[5] == 166) != (322 <= t < 352) or (t == 324 and row[63] != 2):
                raise ValueError(f'Retry clip or cue at {t}')
        tap = step < 2 and 320 <= t < 325
        cancel = step == 0 and n < 2 and 398 <= t < 545 and (t-398)%24 < 4
        if row[60] != expected or row[4] != (2048 if tap else 2 if cancel else 0):
            raise ValueError(f'Unexpected inventory or input at {t}')
        if any(word & 65535 != 0x29f0 for word in row[56:60]):
            raise ValueError(f'Missing table at {t}')
        for k in range(8):
            actual = actor(row, k)
            if k == 0 and (step == 2 or (step == 1 and t >= 324)):
                if any(actual):
                    raise ValueError(f'Returned item still active at {t}')
                continue
            item, x, z, turn, power, _ = records[k+4]
            parent = row[56+k//2] >> 16
            if actual[:10] != (item, power-1, power-1, power, 0, turn*16384,
                               32*x+16, 136, 32*z+16, parent):
                raise ValueError(f'Actor {k} changed at {t}')


def snapshots(root, lab, run):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    saving = run in (2160, 2161, 2164, 2165, 2166, 2172, 2175)
    if (len(rows) != 3400 or len(play) < 862 or rows[-1][2] != (94 if saving else 0)
            or any(t != r[1] or r[0] != 'ABCDUVYZ'.index(lab) for t, r in enumerate(rows))
            or any(r[2] != 0 or t != r[3] for t, r in enumerate(play))):
        raise ValueError(f'Incomplete boot R{run} {lab}')
    continuing = run in (2169, 2173)
    if saving or continuing:
        if [play[t][4] for t in (650, 758, 820, 858)] != [8, 1, 128 if continuing else 0, 1]:
            raise ValueError('Unexpected save input')
    post = root/f'mount{run}{lab}/post'
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    if resident_key(data, 1) != KEY:
        raise ValueError('Resident changed')
    return play, post, data


def layout_files(folder):
    return {p.name: p.read_bytes() for p in folder.glob('Outdoor-*') if p.is_file()}


def check_cold(root, start):
    for n, lab in enumerate('ABCDUVYZ'):
        seed = root/f'mount2136{lab}/post'
        inv = inventories((seed/'garden_plus.dat').read_bytes())
        pockets = [0x2bc7]*16
        if n >= 4:
            pockets[12] = EMPTY
        key = 'Player 1 pockets'
        inv[key] = struct.pack('<16I', *pockets)+inv[key][64:]
        records = layout(n, 1)
        play, prior, data = snapshots(root, lab, start)
        check_actors(play, n, 0, records)
        if inventories(data) != inv or (start == 2160 and layout_files(prior) != layout_files(seed)):
            raise ValueError('Unexpected change after failed pickup')
        play, post, data = snapshots(root, lab, start+1)
        check_actors(play, n, 1, records)
        pockets[n] = EMPTY
        inv[key] = struct.pack('<16I', *pockets)+inv[key][64:]
        after = records.copy()
        del after[4]
        check_save(prior, post, 2, records, after, inv, pocket_slots={4:n})
        play, restart, data = snapshots(root, lab, 2168 if start == 2165 else 2162)
        check_actors(play, n, 2, records)
        if (inventories(data) != inv or layout_files(restart) != layout_files(post)
                or play[250][7] != 43):
            raise ValueError('Pickup did not persist')
    print('Eight failed transfers, eight successful retries and eight cold reloads')




def check_refresh(root):
    for n, lab in enumerate('ABCDUVYZ'):
        seed = root/f'mount2136{lab}/post'
        original = layout_files(seed)
        pending = f'{PREFIX}.pending'
        latest = f'{PREFIX}-0.bin'
        records = layout(n, 1)
        inv = inventories((root/f'mount2160{lab}/post/garden_plus.dat').read_bytes())
        for run in (2160, 2164, 2165, 2169):
            play, post, data = snapshots(root, lab, run)
            check_actors(play, n, 0, records)
            files = layout_files(post)
            if inventories(data) != inv or play[250][7] != 42:
                raise ValueError('Unexpected clean save')
            stamp = tuple(struct.unpack_from('<I', data, off)[0] for off in (0xa0, 0x6c28))
            recovered = pending_candidate(files[pending], KEY, stamp, inv['Player 1 dresser'], 41)
            if run == 2169:
                if play[820][4] != 128 or len(play) < 1500 or play[-1][5:8] != (12, 6, 42):
                    raise ValueError('Save and Continue did not return to town')
                check_actors(play[-620:], n, 3, records)
            if run in (2165, 2169):
                if not recovered or recovered[:2] != (42, records) or files[pending][:1816] != files[latest]:
                    raise ValueError('No current recovery copy')
                files[pending] = original[pending]
            elif recovered:
                raise ValueError('Expected stale checksum before fix')
            if files != original:
                raise ValueError('Clean save changed a layout')
        for run, source, generation in ((2163, 2160, 41), (2167, 2165, 42), (2171, 2169, 42)):
            play, post, data = snapshots(root, lab, run)
            expected_records = records.copy()
            if generation == 41:
                for k in range(4, 12):
                    item, x, z, turn, power, song = records[k]
                    expected_records[k] = item, x, z, turn, 3-power, song
            check_actors(play, n, 3, expected_records)
            if play[250][7] != generation or inventories(data) != inv:
                raise ValueError(f'Damaged layout restart R{run} {lab}')
            expected = layout_files(root/f'mount{source}{lab}/post')
            damaged = expected.copy()
            raw = bytearray(expected[latest])
            raw[-1] ^= 1
            damaged[latest] = bytes(raw)
            if (layout_files(root/f'damaged{source}{lab}') != damaged or
                    layout_files(post) != (damaged if generation == 41 else expected)):
                raise ValueError('Wrong repair or other layout files changed')
    print('Verified stale recovery fallback and clean-save repair for eight save copies')


def guarded_files(original, lab):
    """Reconstruct each private negative fixture without touching the save."""
    files = original.copy()
    name = f'{PREFIX}.pending'
    journal = bytearray(files.pop(name))
    if journal[:1816] != files[f'{PREFIX}-0.bin'] or len(journal) != 1828:
        raise ValueError('Unexpected baseline journal')
    if lab == 'A':
        return files
    if lab == 'B':
        del journal[-4:]
    elif lab == 'C':
        journal[-1] ^= 1
    else:
        if lab == 'D':
            journal[1815] ^= 1
        elif lab == 'Y':
            journal[:1816] = files[f'{PREFIX}-1.bin']
        else:
            if lab == 'U':
                journal[4] ^= 1
            elif lab == 'V':
                struct.pack_into('<II', journal, 1816, 1, 2)
                struct.pack_into('<I', journal, 8, 43)
            elif lab == 'Z':
                journal[12:1812] = files[f'{PREFIX}-1.bin'][12:1812]
            else:
                raise ValueError(lab)
            struct.pack_into('<I', journal, 1812, fingerprint(journal[:1812]))
        struct.pack_into('<I', journal, 1824, fingerprint(journal[:1824]))
    files[name] = bytes(journal)
    return files


def check_guards(root):
    for n, lab in enumerate('ABCDUVYZ'):
        original = root/f'mount2136{lab}/post'
        source = root/f'guard2172{lab}'
        expected = guarded_files(layout_files(original), lab)
        native = (original/'garden_plus.dat').read_bytes()
        if (layout_files(source) != expected or expected == layout_files(original)
                or (source/'garden_plus.dat').read_bytes() != native):
            raise ValueError(f'Invalid journal fixture {lab}')
        records = layout(n, 1)
        inv = inventories((root/f'mount2165{lab}/post/garden_plus.dat').read_bytes())
        for run in (2172, 2173):
            play, post, data = snapshots(root, lab, run)
            check_actors(play, n, 0, records)
            if (play[250][7] != 42 or inventories(data) != inv
                    or data[0x6c28:0x6c2c] == native[0x6c28:0x6c2c]
                    or int.from_bytes(data[:4], 'little') != int.from_bytes(native[:4], 'little')+2
                    or layout_files(post) != expected):
                raise ValueError(f'Unexpected clean save R{run} {lab}')
            if run == 2173:
                if len(play) < 1500 or play[-1][5:8] != (12, 6, 42):
                    raise ValueError(f'Failed to resume {lab}')
                check_actors(play[-620:], n, 3, records)

        prior = root/f'mount2172{lab}/post'
        play, post, data = snapshots(root, lab, 2175)
        check_actors(play, n, 1, records)
        pockets = bytearray(inv['Player 1 pockets'])
        struct.pack_into('<I', pockets, 4*n, EMPTY)
        inv['Player 1 pockets'] = bytes(pockets)
        after = records.copy()
        del after[4]
        check_save(prior, post, 2, records, after, inv, pocket_slots={4: n})
        if layout_files(post) != layout_files(root/f'mount2166{lab}/post'):
            raise ValueError(f'Retry differs from the healthy control {lab}')
        play, restart, data = snapshots(root, lab, 2176)
        check_actors(play, n, 2, records)
        if (play[250][7] != 43 or inventories(data) != inv
                or layout_files(restart) != layout_files(post)):
            raise ValueError(f'Failed to reload the new layout {lab}')
    print('16 guarded clean saves, eight changed saves and eight cold reloads passed')


def compare(root):
    inv = inventories((root/'waseedA/garden_plus.dat').read_bytes())
    for case, (a, b) in enumerate(zip('ABCD', 'UVYZ')):
        room, town = (capture(root, lab, 2158)[0] for lab in (a, b))
        check(room, case, False)
        check(town, case, True)
        end = 1240 if case < 3 else 702
        for t in range(620, end):
            if (room[t][4:6] != town[t][4:6] or room[t][8] != town[t][8] or
                    room[t][30:] != town[t][30:] or room[t][21:23] != town[t][21:23]):
                raise ValueError(f'Indoor mismatch {a}/{b} at {t}')
        for lab in (a, b):
            check_files(root, lab, 2158, inv)
        repeat = capture(root, b, 2159)[0]
        check(repeat, case, True, True)
        check_files(root, b, 2159, inv)
    print('Full pockets, changes during reach, three interruptions and control passed')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
    for start in (2160, 2165):
        check_cold(Path(sys.argv[1]), start)
    check_refresh(Path(sys.argv[1]))
    check_guards(Path(sys.argv[1]))
