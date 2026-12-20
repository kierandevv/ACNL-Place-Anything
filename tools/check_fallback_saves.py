"""Verify both save paths with the 256 KiB model fallback on EUR WA."""
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_cluster_walk import (KEY, PREFIX, ROW, check_buildings, check_town, decode, distance,
                                fingerprint, inventories, layout_files, pending_candidate,
                                pos, resident_key)
from check_stream_order import devices_match


def expected(source, n, switched, *, pickup=None):
    files = layout_files(source)
    current = files[f'{PREFIX}-0.bin']
    gen, records = decode(current, KEY, 0)
    shelf = (32 if n % 2 else 39) if pickup is None else pickup
    pocket = 2 if n % 4 >= 2 else 1
    if gen != 42 or len(records) != 48 or records[shelf][0] != 0x2d42:
        raise ValueError('Unexpected starting layout')
    target = bytearray(current)
    struct.pack_into('<I', target, 8, gen+1)
    if switched:
        # Power states one and two differ in both bits. Preserve yaw and song.
        target[12+10*4+6] ^= 12
    start = 12+10*shelf
    target[start:start+10] = bytes(10)
    struct.pack_into('<I', target, len(target)-4, fingerprint(target[:-4]))
    files[f'{PREFIX}-1.bin'] = bytes(target)
    inv = inventories((source/'garden_plus.dat').read_bytes())
    for key, index, old, new in [('Player 1 dresser', shelf, 0x2d42, 0x7ffe),
                                 ('Player 1 pockets', pocket, 0x7ffe, 0x2d42)]:
        buf = bytearray(inv[key])
        if struct.unpack_from('<I', buf, index*4)[0] != old:
            raise ValueError('Unexpected starting inventory')
        struct.pack_into('<I', buf, index*4, new)
        inv[key] = bytes(buf)
    return files, inv, records, shelf


def check_files(post, files, inv):
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    if resident_key(data, 1) != KEY or inventories(data) != inv:
        raise ValueError(f'Inventory mismatch in {post}')
    actual = layout_files(post)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        if actual[name] != files[name]:
            raise ValueError(f'Unexpected layout bytes in {post} slot {slot}')
    stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
    pending = actual[f'{PREFIX}.pending']
    if (pending[:1816] != files[f'{PREFIX}-1.bin'] or
            not pending_candidate(pending, KEY, stamp, inv['Player 1 dresser'], 42)):
        raise ValueError(f'Recovery journal mismatch in {post}')


def trace(root, run, lab, n):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
    visits = [[r for r in group if r[3] != 0xffffffff]
              for room, group in groupby(rows, key=lambda r: r[2]) if room == 0]
    last = {2371: 96, 2376: 0, 2378: 96, 2387: 0, 2389: 94}.get(run)
    route = [94, 99, 0]
    if last is not None:
        route += [96] if last == 96 else [96, last]
    if rooms != route:
        raise ValueError(f'Unexpected rooms R{run} {lab} {rooms}')
    play = visits[0]
    if (len(rows) != (5400 if run >= 2387 else 4800) or len(play) < 2290
            or any(r[:2] != (n, i) for i, r in enumerate(rows))
            or any(r[3] != i or r[60] >> 31 for visit in visits for i, r in enumerate(visit))
            or any(r[14] != 128*1024 for r in play[70:1260])
            or any(r[15] and (r[15] != 256*1024 or r[63] < 128*1024)
                   for visit in visits for r in visit)):
        raise ValueError(f'Invalid pressure trace R{run} {lab}')
    return play, visits[1] if len(visits) == 2 else []


def check_route(play, records):
    seen = 0
    for row in play[:1260]:
        seen |= row[12] | row[13] << 32
    if seen != sum(1 << i for i in records):
        raise ValueError('Incorrect set of ready records on three crossings')


def verify(root, n, lab, save, reload_run, switched):
    files, inv, original, shelf = expected(root/f'open2269{lab}', n, switched)
    saved = decode(files[f'{PREFIX}-1.bin'], KEY, 1)[1]
    if reload_run == 2388:
        # Ensure the damaged input was made from this exact native save.
        seed = root/f'fault2388{lab}'
        post = root/f'mount{save}{lab}/post'
        damaged = layout_files(post)
        name = f'{PREFIX}-1.bin'
        raw = bytearray(damaged[name])
        raw[-1] ^= 1
        damaged[name] = bytes(raw)
        if (layout_files(seed) != damaged or (seed/'garden_plus.dat').read_bytes()
                != (post/'garden_plus.dat').read_bytes()):
            raise ValueError('Incorrect recovery fixture')
    check_files(root/f'mount{save}{lab}/post', files, inv)
    first, back = trace(root, save, lab, n)
    check_route(first, original)
    # Two title-return captures had less than 392 KiB free at refusal.
    # Keep those single-pool controls separate from successful allocations.
    limited = save == 2389 and lab in 'BC'
    budget = 0 if limited else 256*1024
    if limited:
        refused = [r for r in first if (r[62] & 255) == 53]
        if (not refused or any(r[63] >= 392*1024 for r in refused)
                or any(r[15] for r in first)):
            raise ValueError(f'Unexpected low-stage control {lab}')
        print(lab, 'single pool at title-return save, refusals', len(refused))
    if (first[1410][14:16] != (42, budget)
            or first[1810][15] != budget or first[2065][15] != budget
            or first[1810][61] != 0x7ffe2d42 or shelf+1 not in first[1810][16:48]
            or any(r[61] != 0x2d427ffe or shelf+1 in r[16:48] for r in first[1811:2065])
            or pos(first[1720])[1] != 911):
        raise ValueError(f'Incorrect transfer or collision R{save} {lab}')
    checks = [(first, 1410, original), (first, 1550, saved)]
    if reload_run is not None:
        check_files(root/f'mount{reload_run}{lab}/post', files, inv)
        cold, _ = trace(root, reload_run, lab, n)
        check_route(cold, saved)
        if (any(r[14] != 43 or r[61] != 0x2d427ffe for r in cold[1260:])
                or any(shelf+1 in r[16:48] for r in cold) or pos(cold[1720])[1] >= 900):
            raise ValueError(f'Incorrect cold restore R{reload_run} {lab}')
        checks.extend([(cold, 1410, saved), (cold, 2130, saved), (cold, 2260, original)])
    if save == 2376:
        if len(back) < 420:
            raise ValueError('Missing return walk')
        for row in back[70:420]:
            x, z = pos(row)
            mask = row[10] | row[11] << 32
            if any(not mask & (1 << i) and distance(p, int(x//32), int(z//32)) <= 1
                   for i, p in saved.items()):
                raise ValueError(f'Adjacent gap after Continue {lab} at {row[3]}')
        print(lab, 'post-Continue model refusals', sum((r[62] & 255) == 53 for r in back[:420]))
    if save == 2387:
        if len(back) <= 410 or any(r[14] != 43 or r[61] != 0x2d427ffe for r in back[250:]):
            raise ValueError('Save and Continue did not return')
        checks.extend([(back, 250, saved), (back, 410, original)])
    for play, t, powers in checks:
        if not devices_match(play[t], 0xfff, powers):
            raise ValueError(f'Device mismatch R{save} {lab} at {t}')
    if reload_run is not None:
        return cold[1410][15] // 1024


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for n, lab in enumerate('ABCDUVYZ'):
        for save, cold in ((2371, 2372), (2376, 2377), (2378, 2383)):
            verify(root, n, lab, save, cold, save != 2371)
        source = 2387 if lab in 'ABUV' else 2389
        other = 2389 if source == 2387 else 2387
        verify(root, n, lab, other, None, True)
        size = verify(root, n, lab, source, 2388, True)
        print(f'{lab} generation 43 verified, recovery from R{source}, {size} KiB at approach')
