"""Validate wall placements and optional cold-start snapshots from isolated EUR WA trials."""
import argparse
import struct
from pathlib import Path

import catalog
import check_layout
from compare_eject import read
from compare_drag import value


def wall_ids(data):
    rows = [r for r in catalog.checklist(data, catalog.audit(data)) if r[1] == 'wall']
    if len(rows) != 119:
        raise ValueError('Unexpected wall item catalog')
    return [int(r[0], 16) for r in sorted(rows, key=lambda r: (r[4], r[0]))]


def survey(rows, item, panel):
    slot = rows[595]
    if (slot[0] != item or not slot[9] or not slot[10] or slot[9] == slot[10]
            or slot[8] & 255 != 2 or slot[11] < 30):
        raise ValueError(f'{item:04X} missing model or panel')
    for t, r in enumerate(rows):
        expected = panel if t < 138 or t >= 796 else item if (
            260 <= t < 398 or 676 <= t < 758) else 0x7ffe
        if (r[0] != item or r[2] != expected
                or r[9] != (slot[9] if 398 <= t < 683 else 0)
                or r[10] != (slot[10] if 138 <= t < 803 else 0)):
            raise ValueError(f'{item:04X} pocket or actor at {t}')


def native(log, item, wide):
    panel = 0x2f3c if wide else 0x2fe3
    expected = (1312, 144, 982) if wide else (1296, 148, 979)
    actor, parent = log[595][9:11]
    if not actor or not parent or actor == parent or log[595][11] < 30:
        raise ValueError(f'{item:04X} missing actor')
    for t, r in enumerate(log):
        linked = 398 <= t < 686
        live = 138 <= t < 803
        pocket = panel if t < 138 or t >= 796 else item if (
            260 <= t < 398 or 679 <= t < 758) else 0x7ffe
        if (r[0] != item or r[2] != pocket or r[10] != (parent if live else 0)
                or r[9] != (actor if linked else 0) or (live and r[15] != int(linked))
                or (linked and (r[8] & 65535) >= 38)):
            raise ValueError(f'{item:04X} native ownership at {t}')
        if 520 <= t < 675 and tuple(value(z) for z in r[12:15]) != expected:
            raise ValueError(f'{item:04X} mounted pivot at {t}')


def blocked(profiles):
    for name, kept, count in zip('UVYZ', (0x29e9, 0x2f81, 0x2a0a, 0x2f81), (999, 0, 0, 1)):
        log = read(profiles[name]/'Pa1204.bin', 2400)
        for r in log[520 if name == 'Z' else 260:]:
            if r[2] != kept or r[15] != count or bool(r[9]) != (name == 'Z'):
                raise ValueError(f'Invalid mount consumed a pocket or changed the support in {name}')
    print('Bare ground, wrong width, wrong face and occupied panel refused')


def movement(profiles, interactions):
    runs = [(1176, 'ABCD', (0x29e9, 0x2f81, 0x2a0a, 0x2e6b)),
            (1177, 'UVYZ', (0x2f81, 0x2f81, 0x2e6b, 0x2e6b)),
            (1187, 'ABCD', (0x2f81, 0x2f81, 0x2e6b, 0x2e6b))]
    if interactions:
        runs.append((1203, 'ABCD', runs[0][2]))
        blocked(profiles)
    for run, names, items in runs:
        for col, (n, item) in enumerate(zip(names, items)):
            rows = read(profiles[n]/f'Pa{run}.bin', 2400)
            wide = item in (0x2f81, 0x2e6b)
            pivot = (1312, 144, 982) if wide else (1296, 148, 979)
            poses = [pivot, (pivot[0], pivot[1], pivot[2]-32), pivot]
            if run == 1203:
                state = rows[640][6] & 255
                if any((r[6]&255) != state for r in rows[640:1940]):
                    raise ValueError('Grab changed the mounted switch')
                if (rows[2050][6]&255 != state) != (item in (0x2a0a, 0x2f81)):
                    raise ValueError('Second tap failed after rotation')
            if not wide and run == 1203:
                poses.extend(((1299, 148, 976), (1296, 148, 973),
                              (1293, 148, 976), pivot))
            elif not wide:
                poses.extend(((1293, 148, 976), (1296, 148, 973),
                              (1299, 148, 976), pivot))
            elif run in (1187, 1203):
                poses.extend(((1302, 144, 960), (1280, 144, 970),
                              (1258, 144, 960), (1248, 144, 982)))
            elif run == 1177 and not col % 2:
                poses.extend(((1302, 144, 960), *((1280, 144, 970),)*3))
            else:
                poses.extend((pivot,)*4)
            for t, xyz in zip((640, 850, 1050, 1250, 1450, 1650, 1850), poses):
                if tuple(value(x) for x in rows[t][12:15]) != xyz:
                    raise ValueError(f'R{run} {n} wrong pivot at {t}')
            if any(r[15] != 1 or r[9:11] != rows[540][9:11] or (r[8]&65535) >= 38
                   for r in rows[540:2150]):
                raise ValueError(f'R{run} {n} detached during motion')
            if (rows[2154][2] != item or rows[2281][2] != (0x2f3c if wide else 0x2fe3)
                    or rows[-1][9:11] != (0, 0)):
                raise ValueError(f'R{run} {n} failed pickup')
    print(f'{4*len(runs)} push and pull sequences, two pickup transfers each')


def restarts(root, profiles, first=1182):
    dual = first != 1182
    rotated = first == 1205
    save_at = 2040 if rotated else 1300
    items = (0x3057, 0x3064, 0x305a, 0x3067) if dual else (0x29e9, 0x2f81, 0x2a0a, 0x2e6b)
    for col, (item, profile) in enumerate(zip(items, profiles)):
        wide = col == 1 if dual else col % 2
        panel = 0x2f3c if wide else 0x2fe3
        pivot = (1312, 144, 982) if wide else (1296, 148, 979)
        initial = None
        for phase in range(4):
            run = first + phase
            rows = read(profile/f'Pa{run}.bin', save_at+240)
            path = root/str(col)/str(run)
            town = (path/'garden_plus.dat').read_bytes()
            check_layout.check_buildings(town)
            inventory = check_layout.inventories(town)
            key = check_layout.fingerprint(town[0x5646:0x5646+44])
            copies = []
            for slot in range(2):
                raw = (path/f'Outdoor-{key:08X}-{slot}.bin').read_bytes()
                copies.append((*check_layout.decode(raw, key, slot), check_layout.supports(raw)))
            _, records, links = max(copies)
            power = ((0, 2, 1, 0), (0, 1, 2, 0))[min(phase, 1)][col]
            if dual and not wide:
                power = 0
            want = {159: (panel, 40, 30, int(rotated), 0, 0), 158: (item, 40, 30, int(rotated), power, 0)}
            if records != (want if phase < 2 else {}) or links != ({158: 159} if phase < 2 else {}):
                raise ValueError(f'R{run} {item:04X} placement or power')
            if initial is None:
                initial = inventory
            if phase >= 2:
                baseline = check_layout.inventories((root/str(col)/'1180'/'garden_plus.dat').read_bytes())
                if dual:
                    bag = bytearray(baseline['Player 1 pockets'])
                    struct.pack_into('<II', bag, 48, panel, item)
                    baseline['Player 1 pockets'] = bytes(bag)
                if inventory != baseline:
                    raise ValueError(f'R{run} {item:04X} inventory not restored')
            elif inventory != initial:
                raise ValueError(f'R{run} {item:04X} unexpected inventory change')
            pockets = (0x7ffe, 0x7ffe) if phase < 2 else (panel, item)
            if (struct.unpack_from('<II', inventory['Player 1 pockets'], 48) != pockets
                    or rows[-1][2:4] != pockets or rows[-1][5] != (save_at if phase < 3 else 0)):
                raise ValueError(f'R{run} {item:04X} pocket transfer')
            for slot, record in records.items():
                if struct.unpack_from('<I', inventory['Player 1 dresser'], 4*slot)[0] != record[0]:
                    raise ValueError(f'R{run} {item:04X} reservation')
            for t, r in enumerate(rows[:save_at]):
                if r[0] != item:
                    raise ValueError('Unexpected trace item')
                target = pivot
                if rotated and (phase or t >= 700):
                    target = (1302, 144, 960) if wide else (1299, 148, 976)
                    if phase == 0 and t < 900:
                        continue
                    if phase < 2 and 1100 <= t < 1700:
                        if 1200 <= t < 1600 and any(r[9:11]):
                            raise ValueError(f'R{run} {item:04X} failed to stream out')
                        continue
                if phase < 3 and 540 <= t < (650 if phase == 2 else save_at):
                    if (not r[9] or not r[10] or r[15] != 1 or (r[8]&65535) >= 38
                            or tuple(map(value, r[12:15])) != target):
                        raise ValueError(f'R{run} {item:04X} attachment at {t}')
                if (phase == 3 or (phase == 2 and t >= 1100)) and any(r[9:11]):
                    raise ValueError(f'R{run} {item:04X} stale actor')
    print(f'R{first}–{first+3} four placement, switch, pickup and empty reload sequences')


def recovery(root, profiles):
    for col, profile in enumerate(profiles):
        for run in range(1209, 1213):
            mounted = run < 1211
            expected = root/str(col)/('1205' if mounted else '1207')
            actual = root/str(col)/str(run)
            town = (actual/'garden_plus.dat').read_bytes()
            check_layout.check_buildings(town)
            if check_layout.inventories(town) != check_layout.inventories((expected/'garden_plus.dat').read_bytes()):
                raise ValueError(f'R{run} inventory mismatch')
            files = list(expected.glob('Outdoor-*'))
            if len(files) != 3 or any(f.read_bytes() != (actual/f.name).read_bytes() for f in files):
                raise ValueError(f'R{run} repair failed')
            log = read(profile/f'Pa{run}.bin', 860)
            pivot = (1302, 144, 960) if col == 1 else (1299, 148, 976)
            for row in log[540:]:
                if mounted:
                    if (not all(row[9:11]) or row[15] != 1 or row[4] != 16384
                            or tuple(map(value, row[12:15])) != pivot
                            or (col == 1 and row[6]&255 != 1)):
                        raise ValueError(f'R{run} incorrect repaired mount')
                elif any(row[9:11]):
                    raise ValueError(f'R{run} removed actor reappeared')
    print('Eight truncated layouts recovered and checked again on restart')


def compare_taps(ids, data, rooms, profiles):
    switches = low = 0
    for phase, names in enumerate(('ABCD', 'UVYZ')):
        for col, name in enumerate(names):
            house = read(rooms[col]/f'Pa{1192+phase}.bin', 13500)
            town = read(profiles[name]/f'Pa{1201+phase}.bin', 13500)
            for i in range(15):
                k = (phase*60+i*4+col) % len(ids)
                model = ids[k]
                item = model-1 if model in (0x3058, 0x305b, 0x3065, 0x3068) else model
                offset = (model-0x2000)*30
                kind = data[offset+17]
                lower = data[offset+25] >> 4 == 5
                a, b = (log[900*i:900*i+900] for log in (house, town))
                using = a[567][4] == 168
                switches += using
                low += lower
                if b[260][2] != item or a[260][2] != model:
                    raise ValueError(f'{model:04X} fixture mismatch')
                for t in range(530, 758):
                    clip = 168 if using and 562 <= t < 594 else (
                        169+lower if 677 <= t < 707 else 12)
                    pocket = 0x7ffe if t < (676 if lower else 679) else item
                    live = t < (683 if lower else 686)
                    for r in (a[t], b[t]):
                        if r[0] != model or r[4] != clip or r[2] != pocket or bool(r[9]) != live:
                            raise ValueError(f'{model:04X} pose or transfer at {t}')
                    # Clock fields can contain scene-specific addresses.
                    if using and (a[t][6]&255) != (b[t][6]&255):
                        raise ValueError(f'{model:04X} switch state at {t}')
                if b[796][2] != (0x2fe3 if k < 89 else 0x2f3c) or b[-1][10]:
                    raise ValueError(f'{model:04X} panel pickup')
    print(f'120 paired trials, {switches} switches, {low} low mounts')


def sounds(profiles, ids, data):
    seen = set()
    lit = 0
    for inside, outside in zip('ABCD', 'UVYZ'):
        room = read(profiles[inside]/'Pa1215.bin', 7200)
        town = read(profiles[outside]/'Pa1216.bin', 7200)
        for t in range(0, 7200, 900):
            a, b = room[t:t+900], town[t:t+900]
            model = a[0][0]
            if model in seen or model not in ids:
                raise ValueError('Unexpected or repeated wall sound trial')
            seen.add(model)
            for r in (a, b):
                if (r[0][0] != model or not r[540][9] or r[680][4] not in (169, 170)
                        or r[736][2] != (model-1 if model == 0x3065 else model)):
                    raise ValueError(f'{model:04X} invalid sound fixture')
                starts = [k for k in range(675, 758) if 0x1000557 in r[k][11:15]
                          and 0x1000557 not in r[k-1][11:15]]
                if starts != [696 if r[680][4] == 169 else 698]:
                    raise ValueError(f'{model:04X} pocket rustle {starts}')
            offset = (model-0x2000)*30
            kind = data[offset+17]
            if kind in (1, 61) and data[offset+27]&0x30:
                lit += 1
                for k in range(530, 675):
                    if a[k][3] != b[k][3] or value(b[k][15]) != min(100, max(0, (579-k)*10)):
                        raise ValueError(f'{model:04X} switch flags or light fade at {k}')

            def cues(log):
                return [(k, cue) for k in range(530, 688) for cue in log[k][7:9]
                        if cue and (k == 530 or cue not in log[k-1][7:9])]
            if cues(a) != cues(b):
                raise ValueError(f'{model:04X} furniture cues {cues(a)} vs {cues(b)}')
    if lit != 16:
        raise ValueError('Missing mounted lights')
    print('32 pairs of furniture cue starts and pocket rustles, 16 light fades')


def pulses(profiles):
    for i, (model, length, cue) in enumerate(((0x2eb1, 161, 0x10008d2), (0x2f26, 99, 0x1000978))):
        for directory in (profiles[i], profiles[i+2]):
            rows = read(directory/'Pa1218.bin', 2120)
            for t in range(530, 1990):
                r = rows[t]
                elapsed = t - (570 if t < 1250 else 1250)
                active = 0 <= elapsed < length
                lit = active and elapsed % 2 == 0 if i == 0 else 570 <= t < 1250
                if (r[0] != model or (r[6]&255) != int(active) or r[3] != (0x1010000 if lit else 0)
                        or (elapsed == 0 and cue not in r[7:9]) or (t == 1950 and r[2] != model)):
                    raise ValueError(f'{model:04X} effect at {t} in {directory}')
    print('Both wall effects triggered twice, reset and returned to pockets')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('item', type=Path)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    parser.add_argument('--saves', type=Path, help='Snapshot root with profile/run subdirectories')
    parser.add_argument('--cold', type=Path, nargs=4, help='Cold-start trace directories 0 through 3')
    parser.add_argument('--sounds', action='store_true', help='Check R1215–16 wall cue timing')
    parser.add_argument('--interactions', action='store_true',
                        help='Include dual-use cold saves and room comparisons from profiles 0 through 3')
    args = parser.parse_args()
    if args.interactions and not args.cold:
        parser.error('--interactions needs the cold profiles')
    if bool(args.saves) != bool(args.cold):
        parser.error('Specify --saves and --cold together')
    if args.saves:
        restarts(args.saves, args.cold)
    profiles = dict(zip('ABCDUVYZ', args.profiles))
    movement(profiles, args.interactions)
    data = args.item.read_bytes()
    ids = wall_ids(data)
    if args.sounds:
        sounds(profiles, ids, data)
    if args.interactions:
        restarts(args.saves, args.cold, 1197)
        restarts(args.saves, args.cold, 1205)
        recovery(args.saves, args.cold)
        if args.sounds:
            pulses(args.cold)
        compare_taps(ids, data, args.cold, profiles)
    seen = set()
    for run, names in ((1169, 'ABCD'), (1170, 'UVYZ')):
        for col, n in enumerate(names):
            log = read(profiles[n]/f'Pa{run}.bin', 13500)
            for trial in range(15):
                j = ((run-1169)*60+4*trial+col) % len(ids)
                item = ids[j]
                survey(log[900*trial:900*trial+900], item, 0x2fe3 if j < 89 else 0x2fef)
                if (profiles[n]/f'Wall{item:04X}.raw').stat().st_size != 16+400*512:
                    raise ValueError('Incomplete frame')
                seen.add(item)
    print(f'{len(seen)} wall models, 120 pickup pairs and frame files')
    for run, names in ((1174, 'ABCD'), (1175, 'UVYZ')):
        for col, n in enumerate(names):
            log = read(profiles[n]/f'Pa{run}.bin', 13500)
            for trial in range(15):
                j = ((run-1174)*60+4*trial+col) % len(ids)
                native(log[900*trial:900*trial+900], ids[j], j >= 89)
                if (profiles[n]/f'Native{ids[j]:04X}.raw').stat().st_size != 16+400*512:
                    raise ValueError('Incomplete mounted frame')
    print('120 native mounts, positions and pickup pairs')
    for n, (dx, dz) in zip('ABCD', ((0, 16), (16, 0), (0, -16), (-16, 0))):
        for run in (1168, 1171, 1173):
            log = read(profiles[n]/f'Pa{run}.bin', 1200)
            linked = run != 1168
            pose = log[580]
            xyz = tuple(value(x) for x in pose[12:15])
            if xyz != (1296+dx, 192 if linked else 80, 976+dz):
                raise ValueError(f'Unexpected source pivot {xyz}')
            if linked and (pose[8] & 65535 >= 38 or pose[10] != 1 or log[970][10]):
                raise ValueError('Attachment mismatch')
            if run == 1173:
                mounted = tuple(value(x) for x in log[750][12:15])
                if mounted != (1296+3*dx/16, 148, 976+3*dz/16):
                    raise ValueError(f'Unexpected mounted pivot {mounted}')
            if log[854 if linked else 851][2] != 0x29e9 or log[1021][2] != 0x2fe3:
                raise ValueError('Incorrect pickup order')


if __name__ == '__main__':
    main()
