"""Check saved wall mounts after switching to a build without new wall placement."""
import argparse
from pathlib import Path
import struct

from check_layout import check_buildings, check_town, decode, fingerprint, inventories, supports
from compare_turn_pickup import read

EMPTY = 0x7ffe
PANEL = 0x2fe3
LAMPS = (0x2a0a, 0x2a0a, 0x2d77, 0x2d0a)


def snapshot(folder):
    data = (folder/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    bag = inventories(data)
    key = fingerprint(data[0x5646:0x5646+44])
    slots = [(folder/f'Outdoor-{key:08X}-{s}.bin').read_bytes() for s in range(2)]
    generation, records = max(decode(raw, key, s) for s, raw in enumerate(slots))
    mounts = supports(slots[generation & 1])
    for shelf, piece in records.items():
        if struct.unpack_from('<I', bag['Player 1 dresser'], 4*shelf)[0] != piece[0]:
            raise ValueError(f'Unbacked item in {folder}')
    return bag, generation, records, mounts


def pickup_snapshot(initial, i):
    bag, gen, records, mounts = snapshot(initial)
    if len(records) != 32 or len(mounts) != 16:
        raise ValueError('Missing original panels')
    target = (LAMPS[i], 43 if i%2 else 40, 29)
    shelf, = [s for s in mounts if records[s][:3] == target]
    parent = mounts.pop(shelf)
    if records[parent][:3] != (PANEL, *target[1:]):
        raise ValueError('Wrong support')
    del records[shelf]
    for part, slot, item in (('dresser', shelf, EMPTY), ('pockets', 12, LAMPS[i])):
        name = f'Player 1 {part}'
        raw = bytearray(bag[name])
        if part == 'pockets' and struct.unpack_from('<I', raw, slot*4)[0] != EMPTY:
            raise ValueError('Pickup slot already occupied')
        struct.pack_into('<I', raw, slot*4, item)
        bag[name] = bytes(raw)
    return bag, gen+1, records, mounts


def verify_save(folder, i, cold):
    expected = pickup_snapshot(folder/'pre', i)
    for path in (folder/'post', cold/'post'):
        if snapshot(path) != expected:
            raise ValueError(f'Unexpected save or inventory change in {path}')


def exercise(rows, i, baseline=False, saving=False):
    lamp = LAMPS[i]
    if rows[340][0] != 2 or rows[340][7] != PANEL or rows[340][10] != 32:
        raise ValueError('Wrong panel layout')
    if baseline:
        if rows[340][4:9] != (16, 16, 0, PANEL, 0) or any(
                r[0] != 2 or r[2] != EMPTY or r[12] != EMPTY or r[10] != 32 for r in rows):
            raise ValueError('Missing original failure')
        return
    for t, power in ((340, 1), (480, 0), (700, 1)):
        if rows[t][7:10] != (PANEL, lamp, power) or not rows[t][6]:
            raise ValueError(f'Wrong model or switch at {t}')
    for t, clip in ((352, 168), (512, 168), (732, 169)):
        if rows[t][11] != clip:
            raise ValueError(f'Wrong clip at {t}')
    for t, r in enumerate(rows):
        if r[2] != (EMPTY if t < 734 else lamp):
            raise ValueError(f'Wrong lamp transfer at {t}')
        if not saving and r[12] != (EMPTY if t < 971 else PANEL):
            raise ValueError(f'Wrong panel transfer at {t}')
    if rows[900][0] != 1 or rows[900][7:9] != (PANEL, 0) or rows[900][10] != 31:
        raise ValueError('Panel missing after lamp pickup')
    if saving:
        if rows[960][3] != 8 or rows[1068][3] != 1:
            raise ValueError('Missing save input')
    elif rows[972][11] != 37 or any(r[0] or r[7] or r[8] or r[10] != 30 for r in rows[1070:]):
        raise ValueError('Stale panel or mount')


def restart(rows, i):
    for r in rows:
        if r[3] or r[2] != LAMPS[i] or r[10] != 31 or r[0] != 1 or r[8]:
            raise ValueError('Unexpected input or stale lamp after restart')
    if any(r[4] or r[7] for r in rows[1280:1320]):
        raise ValueError('Failed to unload')
    for r in rows[340:1100]+rows[1550:]:
        if r[7] != PANEL or not r[6]:
            raise ValueError('Missing panel or neighbouring lamps')


def single_mount(rows, i, dual):
    item = ((0x3057, 0x3064, 0x305a, 0x3067) if dual else (0x29e9, 0x2f81, 0x2a0a, 0x2e6b))[i]
    wide = i == 1 if dual else i % 2
    panel = 0x2f3c if wide else PANEL
    for t in (340, 480, 700):
        r = rows[t]
        if (r[0], r[2], r[4], r[7], r[8], r[10], r[12]) != (2, EMPTY, 2, panel, item+int(dual), 2, EMPTY):
            raise ValueError(f'{item:04X} missing mount at {t}')
    if rows[900][7:9] != (panel, 0) or rows[900][2] != EMPTY or rows[900][12] != item:
        raise ValueError(f'{item:04X} wrong first pickup')
    if any(r[0] or r[4] or r[7] or r[8] or r[10] or r[2] != panel or r[12] != item for r in rows[1070:]):
        raise ValueError(f'{item:04X} wrong final pockets or stale actors')


def opt_in(root):
    for i in range(4):
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        off = read(folder/'Pa1923.bin', 1600)
        if any(r[0] or r[3] != off[0][3] or r[5] or r[7] or r[10] for r in off):
            raise ValueError('Unexpected mount, transfer or save without opt-in')
        for run, fixture in ((1924, 1184), (1925, 1199)):
            bag, gen, records, mounts = snapshot(root/f'wallSaves/{i}/{fixture}')
            panel, item = struct.unpack_from('<II', bag['Player 1 pockets'], 48)
            if records or mounts or (run == 1924 and off[0][2:4] != (panel, item)):
                raise ValueError('Unexpected fixture')
            rows = read(folder/f'Pa{run}.bin', 1200)
            for t, r in enumerate(rows):
                if r[0] != 1 or r[2:4] != (panel if t < 138 else EMPTY, item if t < 398 else EMPTY):
                    raise ValueError(f'Unexpected Display transfer at {t}')
            if any(not r[6] or not r[7] or r[8] != item + int(run == 1925)
                   or r[10] != 1 for r in rows[630:960]):
                raise ValueError('Missing support or wrong mounted model')
            if rows[960][4:6] != (8, 960) or rows[1068][4] != 1:
                raise ValueError('Missing mount save')
            stored, version, pieces, links = snapshot(root/f'mount{run}{i}/post')
            child, = links
            parent = links[child]
            if (version != gen+1 or len(pieces) != 2 or pieces[child][0] != item
                    or pieces[parent][0] != panel or pieces[parent][1:3] != pieces[child][1:3]):
                raise ValueError('Wrong saved item or support')
            expected = dict(bag)
            for part, slots in (('pockets', ((12, EMPTY), (13, EMPTY))),
                                ('dresser', ((parent, panel), (child, item)))):
                key = f'Player 1 {part}'
                data = bytearray(expected[key])
                for slot, value in slots:
                    struct.pack_into('<I', data, slot*4, value)
                expected[key] = bytes(data)
            if stored != expected:
                raise ValueError('Unexpected inventory changes')
            cold = read(folder/f'Pa{run+2}.bin', 1360)
            single_mount(cold[:1100], i, dual=run == 1925)
            if cold[1130][3] != 8 or cold[1238][3] != 1:
                raise ValueError('Missing pickup save')
            if snapshot(root/f'mount{run+2}{i}/post') != (bag, gen+2, {}, {}):
                raise ValueError(f'Inventory or layout failed to round trip in {run}, profile {i}')
    print('Four opt-out controls, eight opt-in saves and eight cold pickup saves passed')


def ordinary(root):
    """Compare non-panel Display with the startup flag off and on."""
    table = 0x29f0
    for i, floor in enumerate((0x3057, 0x3064, 0x305a, 0x3067)):
        top = 0x2f28 if floor == 0x3064 else floor
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        off, on = (read(folder/f'Pa{run}.bin', 1600) for run in (1928, 1929))
        for t, (a, b) in enumerate(zip(off, on)):
            if a[0] or b[0] != 1 or a[4] != b[4] or a[11:16] != b[11:16]:
                raise ValueError(f'Flag, input, offset, clip or action differs at {i}/{t}')
            base = table if 138 <= t < 931 else floor if 1178 <= t < 1461 else 0
            child = top if 398 <= t < 764 else 0
            pocket = table if t < 1040 else floor
            for r in (a, b):
                if r[2:4] != (EMPTY if base else pocket, EMPTY if child else top):
                    raise ValueError(f'Wrong pocket transfer at {i}/{t}')
                if (r[6], bool(r[7]), r[8], r[15]) != (base, bool(child), child, bool(base)+2*bool(child)):
                    raise ValueError(f'Wrong model or live slots at {i}/{t}')
                if top == 0x2f28 and 620 <= t < 760 and r[9] != int(t >= 656):
                    raise ValueError(f'Desktop TV switch failed at {t}')
    print('Four paired tabletop and four paired floor trials passed')


def check_retry_motion(rows, case, wide):
    # The action leaves pockets one update before the idle clip appears.
    expected = [(12, 6)] * len(rows)
    menus = ((0, 260, 640, 900), (0, 260, 900), (0, 260, 520, 900))[case]
    for start in menus:
        close = start + 235
        if rows[close][14] == 22:
            close += 1
        expected[start+16] = (12, 22)
        expected[start+17:close] = [(26, 22)] * (close-start-17)
        expected[close] = (26, 6)
    pickups = [(1210, 169+wide), (1410, 37)]
    if case == 0:
        pickups.append((540, 37))
    elif case == 2:
        pickups.append((800, 169+wide))
    for start, clip in pickups:
        end = start + (27 if clip == 37 else 31)
        expected[start+1] = (12, 196)
        expected[start+2:end] = [(clip, 196)] * (end-start-2)
        expected[end] = (clip, 6)
    for t, (r, state) in enumerate(zip(rows, expected)):
        if r[13:15] != state:
            raise ValueError(f'Unexpected clip/action {r[13:15]} at {t}, expected {state}')


def refusals(root):
    """Check incompatible width, rear approach and occupied panel, then retry."""
    items = (0x29e9, 0x2f81, 0x3057, 0x3064)
    models = (0x29e9, 0x2f81, 0x3058, 0x3065)
    for i, item in enumerate(items):
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        wide = i % 2
        right, wrong = (0x2f3c, PANEL) if wide else (PANEL, 0x2f3c)
        delay = 1 if wide else 4
        for case in range(3):
            old, new = (read(folder/f'Pa{run+case}.bin', 1600) for run in (1930, 1933))
            for rows in (old, new):
                check_retry_motion(rows, case, wide)
            occupied = case == 2
            denied = 658 if occupied else 398
            retry = 778 if case == 0 else 1038
            reason = (57+wide, 59, 60)[case]
            for t, (a, b) in enumerate(zip(old, new)):
                error = f'profile {i}, case {case}, update {t}'
                sent = 10 if t >= 138 else 0
                if denied <= t < retry:
                    if (a[5], b[5]) != (5, reason):
                        raise ValueError(f'Wrong refusal at {error}')
                elif a[5] != sent or b[5] != sent:
                    raise ValueError(f'Wrong Display result at {error}')
                if (a[0] != 1 or a[:5] != b[:5] or a[6] != b[6] or a[8] != b[8]
                        or a[10:13] != b[10:13] or a[15] != b[15]):
                    raise ValueError(f'Input, models or motion changed at {error}')
                first = occupied and 398 <= t < 800+delay
                second = 1038 <= t < 1210+delay
                child = models[i] if first else 0
                if second:
                    child = models[i ^ 2 if occupied else i]
                base = right if 138 <= t < 1411 else 0
                if case == 0:
                    base = wrong if 138 <= t < 541 else right if 778 <= t < 1411 else 0
                if (b[6], b[8]) != (base, child) or bool(a[7]) != bool(child) or bool(b[7]) != bool(child):
                    raise ValueError(f'Unexpected display at {error}')
                pockets = [wrong if not case else right, item, (right, wrong, items[i ^ 2])[case]]
                if base:
                    pockets[2 if not case and base == right else 0] = EMPTY
                if child:
                    pockets[2 if occupied and second else 1] = EMPTY
                if [b[2], b[3], b[10]] != pockets:
                    raise ValueError(f'Lost or duplicated item at {error}')
            if new[-1][15]:
                raise ValueError(f'Incorrect pickup in case {case}, profile {i}')
    print('12 original refusals, 12 specific messages and all 24 retries passed')


def compare(root):
    for i in range(4):
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        for run in range(1914, 1919):
            saving = run >= 1917
            exercise(read(folder/f'Pa{run}.bin', 1200 if saving else 1600),
                     i, baseline=run == 1914, saving=saving)
        for run in (1919, 1920):
            restart(read(folder/f'Pa{run}.bin', 1600), i)
            verify_save(root/f'mount{run-2}{i}', i, root/f'mount{run}{i}')
        for run in (1921, 1922):
            single_mount(read(folder/f'Pa{run}.bin', 1600), i, dual=run == 1921)
    print('Four original failures, eight dense pickups, eight verified cold saves, eight single mounts')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--refusals', action='store_true', help='Check R1930-35 instead')
    mode.add_argument('--ordinary', action='store_true', help='Check R1928-29 instead')
    mode.add_argument('--opt-in', action='store_true', help='Check R1923-27 instead')
    args = parser.parse_args()
    if args.refusals:
        refusals(args.root)
    elif args.ordinary:
        ordinary(args.root)
    elif args.opt_in:
        opt_in(args.root)
    else:
        compare(args.root)
