"""Check two or three lights on the same moving ranch table in Azahar."""
import argparse
from math import cos, pi, sin
from pathlib import Path
import struct

from check_carried_light import PREFIX, ROW, clips, marked_frames, point, seal, table_fixture, verify_recovery
from check_cluster_walk import crc32c


def pair(root, bits, trio=False, distant=False):
    data, files = table_fixture(root, bits)
    data = bytearray(data)
    struct.pack_into('<I', data, 0x9390+4*45, 0x2c7e)
    if trio:
        struct.pack_into('<I', data, 0x9390+4*44, 0x29e6)
    if distant:
        struct.pack_into('<I', data, 0x9390+4*43, 0x2a28)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    for slot in range(2):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*45, 0x2c7e, 169, 29, 8 if bits & 2 else 4, 13, 45, 47)
        if trio:
            struct.pack_into('<I6B', layout, 12+10*44, 0x29e6, 168, 28, 8, 12, 44, 47)
        if distant:
            struct.pack_into('<I6B', layout, 12+10*43, 0x2a28, 45, 29, 4, 11, 43, 112)
        files[name] = layout
    return seal(data, files)


def active_points(row):
    # Process order can change when the extra actor takes a slot.
    return sorted((point(row, pos), point(row, rgb), point(row, end)[0])
                  for flag, pos, rgb, end in ((32, 33, 38, 36), (51, 57, 60, 52))
                  if row[flag])


def check(root, run, bits, ffmpeg):
    lab, seed = 'ABCD'[bits], 'UVYZ'[bits]
    distant = run in (2863, 2864)
    trio = distant or run in (2861, 2862, 2873, 2875)
    folder = 'trio2861' if trio else 'double2858'
    if distant:
        folder = 'far2863'
    verify_recovery(root, run, lab, root/(folder+seed), *pair(root, bits, trio, distant),
                    count=3+trio+distant)
    missing = 0
    base = root/f'azdense{lab}'
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 1650]
    if [r[3] for r in rows] != list(range(1650)):
        raise ValueError(f'{trace} incomplete route')
    if run == 2864:
        control = trace.with_name('Pa2862.bin')
        baseline = [r for r in ROW.iter_unpack(control.read_bytes()) if r[3] < 1650]
        for t in range(200, 1650):
            if not rows[t][45] or rows[t][47] or rows[t][45] != rows[200][45]:
                raise ValueError(f'{trace} distant lamp missing or powered at {t}')
            if active_points(rows[t]) != active_points(baseline[t]):
                raise ValueError(f'{trace} distant lamp changed illumination at {t}')
    desk = run != 2858
    turn = 164 if (bits < 2) != desk else 165
    changes = [(t, rows[t][31]) for t in range(201, 1650) if rows[t][31] != rows[t-1][31]]
    if changes != clips(turn)[:-2]+[(1362, 159), (1368, 12), (1522, 166), (1552, 12)]:
        raise ValueError(f'{trace} unexpected motion {changes}')
    route, errors = [], []
    owners = {}
    for t in range(200, 1650):
        r = rows[t]
        if (r[:3] != (bits+4, rows[0][1]+t, 0) or not r[10] or r[27] != 0x29f0
                or not r[17] or not r[18] or r[17] == r[18] or r[8] != r[18]):
            raise ValueError(f'{trace} scene or process at {t}')
        picked = t >= 1524
        item = 0x2c7e if desk else 0x2c17
        if r[48:51] != ((4, 0xfff8, 0x7ffe) if picked else (0, 0xfffc, item)):
            raise ValueError(f'{trace} transfer at {t}')
        yaw = r[29]*pi/32768
        tx, ty, tz = point(r, 11)
        if ty != 112 or r[15] != 11200:
            raise ValueError(f'{trace} table height at {t}')
        route.append((*r[11:17], r[29], r[31]))

        expected = set()
        for i, (model, actor) in enumerate(((21, 20), (41, 54))):
            target = i == desk
            if bool(r[actor]) != (not target or t < 1531):
                raise ValueError(f'{trace} actor {i} at {t}')
            if target and picked:
                continue
            dx = 16 if i else -16
            x = tx+dx*cos(yaw)+16*sin(yaw)
            z = tz+16*cos(yaw)-dx*sin(yaw)
            errors.extend(abs(a/100-b) for a, b in zip(r[model:model+3], (x, 136, z)))
            powered = ((bits >> i) & 1) ^ (target and t >= 1365)
            if r[model+3] != powered:
                raise ValueError(f'{trace} switch {i} at {t}')
            if powered:
                expected.add(model)
        if trio:
            active = r[32]+r[51]
            wanted = 1 + bool(expected)
            if active != wanted:
                if run not in (2861, 2863) or active != 1 or t >= 1524:
                    raise ValueError(f'{trace} {active}/{wanted} active at {t}')
                missing += 1
            if run in (2873, 2875):
                # Yellow follows the back corner even when the two front
                # lights share a point. The desk lamp is on the right.
                x, y, z = point(r, 33)
                if (not r[32] or point(r, 38)[2] or y != 160
                        or abs(x-(tx-16*cos(yaw)-16*sin(yaw))) > .02
                        or abs(z-(tz-16*cos(yaw)+16*sin(yaw))) > .02):
                    raise ValueError(f'{trace} back corner at {t}')
                if bits in (1, 3) and t >= 1365:
                    if bits == 1 and t < 1524:
                        target = 1296+4*min(t-1364, 8)
                    else:
                        start = 1524 if bits == 1 else 1365
                        target = 1328-4*min(t-start+1, 8)
                    if point(r, 57) != (target, 160, 944) or not r[51]:
                        raise ValueError(f'{trace} front point at {t}')
                    continue
            # The third pivot is inferred from the support. With all three
            # lit the grouped point can interpolate between nearest lamps.
            if run == 2861 or len(expected) == 2:
                continue
            targets = [(tx-16*cos(yaw)-16*sin(yaw), tz-16*cos(yaw)+16*sin(yaw))]
            targets += [(r[m]/100, r[m+2]/100) for m in expected]
            for flag, pos in ((32, 33), (51, 57)):
                if r[flag]:
                    x, y, z = point(r, pos)
                    match = [p for p in targets if abs(p[0]-x)<.02 and abs(p[1]-z)<.02]
                    if len(match) != 1 or y != 160:
                        raise ValueError(f'{trace} pivot at {t} {point(r,pos)} {targets}')
                    targets.remove(match[0])
            continue
        for flag, pos, end, rgb, mask in ((32, 33, 36, 38, 55), (51, 57, 52, 60, 53)):
            last = point(rows[t-1], end)[0]
            if point(r, end)[0] != min(100, max(0, last+(10 if r[flag] else -10))):
                raise ValueError(f'{trace} fade {flag} at {t}')
            if not r[flag]:
                continue
            x, y, z = point(r, pos)
            matches = [m for m in expected if abs(x-r[m]/100)<.001 and abs(z-r[m+2]/100)<.001]
            if (len(matches) != 1 or owners.setdefault(matches[0], flag) != flag or y != 160
                    or r[mask] != 11 or any(abs(v-.32) > 1e-6 for v in point(r, rgb))):
                raise ValueError(f'{trace} source {flag} at {t}')
            expected.remove(matches[0])
        if expected:
            raise ValueError(f'{trace} missing sources {expected} at {t}')
    if max(errors) > .02:
        raise ValueError(f'{trace} offset {max(errors)}')
    for i, z in enumerate((928, 896, 864, 896, 928)):
        if point(rows[250+130*i], 11) != (1312, 112, z):
            raise ValueError(f'{trace} slide {i}')
    for i in range(1, 5):
        if rows[730+130*i][29] != (i*16384*(1 if turn == 164 else -1)) % 65536:
            raise ValueError(f'{trace} rotation {i}')
    if trio:
        if run == 2861 and missing != (159, 1324, 1165, 1324)[bits]:
            raise ValueError(f'{trace} missing source baseline changed')
        if run == 2863 and missing != (0, 159, 0, 1165)[bits]:
            raise ValueError(f'{trace} distant lamp baseline changed')
        print(run, lab, 'missing point updates', missing)
        return turn, route
    ticks = [320, 829, 1248, 1400, 1600]
    bright = {t: int((frame[35:105, 120:285].min(axis=2) >= 230).sum())
              for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, ticks)}
    # The lantern has a white highlight. The desk light alone stays below this threshold.
    for t in ticks:
        lit = bool(bits & 1)
        if not desk and t >= 1400:
            lit = not lit and t < 1524
        if (lit and bright[t] < 25) or (not lit and bright[t] > 5):
            raise ValueError(f'{trace} lantern highlight at {t}')
    print(run, lab, round(max(errors), 5), *(bright[t] for t in ticks))
    return turn, route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    reference = {}
    for run in (2858, 2859, 2861, 2862, 2863, 2864, 2873, 2875):
        for bits in range(4):
            turn, route = check(args.root, run, bits, args.ffmpeg)
            if reference.setdefault(turn, route) != route:
                raise ValueError(f'{run} {bits} inconsistent table motion')


if __name__ == '__main__':
    main()
