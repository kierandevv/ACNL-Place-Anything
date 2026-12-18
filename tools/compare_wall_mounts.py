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


def movement(profiles):
    for run, names, items in ((1176, 'ABCD', (0x29e9, 0x2f81, 0x2a0a, 0x2e6b)),
                              (1177, 'UVYZ', (0x2f81, 0x2f81, 0x2e6b, 0x2e6b)),
                              (1187, 'ABCD', (0x2f81, 0x2f81, 0x2e6b, 0x2e6b))):
        for col, (n, item) in enumerate(zip(names, items)):
            rows = read(profiles[n]/f'Pa{run}.bin', 2400)
            wide = item in (0x2f81, 0x2e6b)
            pivot = (1312, 144, 982) if wide else (1296, 148, 979)
            poses = [pivot, (pivot[0], pivot[1], pivot[2]-32), pivot]
            if not wide:
                poses.extend(((1293, 148, 976), (1296, 148, 973),
                              (1299, 148, 976), pivot))
            elif run == 1187:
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
    print('Twelve push and pull sequences, two pickup transfers each')


def restarts(root, profiles):
    for col, (item, profile) in enumerate(zip((0x29e9, 0x2f81, 0x2a0a, 0x2e6b), profiles)):
        wide = col % 2
        panel = 0x2f3c if wide else 0x2fe3
        pivot = (1312, 144, 982) if wide else (1296, 148, 979)
        initial = None
        for phase in range(4):
            run = 1182 + phase
            rows = read(profile/f'Pa{run}.bin', 1540)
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
            want = {159: (panel, 40, 30, 0, 0, 0), 158: (item, 40, 30, 0, power, 0)}
            if records != (want if phase < 2 else {}) or links != ({158: 159} if phase < 2 else {}):
                raise ValueError(f'R{run} {item:04X} placement or power')
            if initial is None:
                initial = inventory
            if phase >= 2:
                if inventory != check_layout.inventories((root/str(col)/'1180'/'garden_plus.dat').read_bytes()):
                    raise ValueError(f'R{run} {item:04X} inventory not restored')
            elif inventory != initial:
                raise ValueError(f'R{run} {item:04X} unexpected inventory change')
            pockets = (0x7ffe, 0x7ffe) if phase < 2 else (panel, item)
            if (struct.unpack_from('<II', inventory['Player 1 pockets'], 48) != pockets
                    or rows[-1][2:4] != pockets or rows[-1][5] != (1300 if phase < 3 else 0)):
                raise ValueError(f'R{run} {item:04X} pocket transfer')
            for slot, record in records.items():
                if struct.unpack_from('<I', inventory['Player 1 dresser'], 4*slot)[0] != record[0]:
                    raise ValueError(f'R{run} {item:04X} reservation')
            for t, r in enumerate(rows[:1300]):
                if r[0] != item:
                    raise ValueError('Unexpected trace item')
                if phase < 3 and 540 <= t < (650 if phase == 2 else 1300):
                    if (not r[9] or not r[10] or r[15] != 1 or (r[8]&65535) >= 38
                            or tuple(map(value, r[12:15])) != pivot):
                        raise ValueError(f'R{run} {item:04X} attachment at {t}')
                if (phase == 3 or (phase == 2 and t >= 1100)) and any(r[9:11]):
                    raise ValueError(f'R{run} {item:04X} stale actor')
    print('Four placement, switch, pickup and empty reload sequences')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('item', type=Path)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    parser.add_argument('--saves', type=Path, help='Snapshot root with profile/run subdirectories')
    parser.add_argument('--cold', type=Path, nargs=4, help='Cold-start trace directories 0 through 3')
    args = parser.parse_args()
    if bool(args.saves) != bool(args.cold):
        parser.error('Specify --saves and --cold together')
    if args.saves:
        restarts(args.saves, args.cold)
    profiles = dict(zip('ABCDUVYZ', args.profiles))
    movement(profiles)
    ids = wall_ids(args.item.read_bytes())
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
