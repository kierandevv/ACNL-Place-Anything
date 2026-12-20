"""Check a lantern and a desk light on the same moving ranch table in Azahar."""
import argparse
from math import cos, pi, sin
from pathlib import Path
import struct

from check_carried_light import PREFIX, ROW, clips, marked_frames, point, seal, table_fixture, verify_recovery
from check_cluster_walk import crc32c


def pair(root, bits):
    data, files = table_fixture(root, bits)
    data = bytearray(data)
    struct.pack_into('<I', data, 0x9390+4*45, 0x2c7e)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    for slot in range(2):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        struct.pack_into('<I6B', layout, 12+10*45, 0x2c7e, 169, 29, 8 if bits & 2 else 4, 13, 45, 47)
        files[name] = layout
    return seal(data, files)


def check(root, run, bits, ffmpeg):
    lab, seed = 'ABCD'[bits], 'UVYZ'[bits]
    verify_recovery(root, run, lab, root/f'double2858{seed}', *pair(root, bits), count=3)
    base = root/f'azdense{lab}'
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 1650]
    if [r[3] for r in rows] != list(range(1650)):
        raise ValueError(f'{trace} incomplete route')
    desk = run == 2859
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
    for run in (2858, 2859):
        for bits in range(4):
            turn, route = check(args.root, run, bits, args.ffmpeg)
            if reference.setdefault(turn, route) != route:
                raise ValueError(f'{run} {bits} inconsistent table motion')


if __name__ == '__main__':
    main()
