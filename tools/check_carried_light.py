"""Verify outdoor lanterns carried on a ranch table in private Azahar recordings."""
import argparse
from math import cos, pi, sin
from pathlib import Path

from check_separate_lights import PREFIX, ROW, fixture, marked_frames, point, seal, verify_recovery


def table_fixture(root, bits):
    data, files = fixture(root, bits, (0x29f0, 0x2c17))
    for slot in range(2):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        table = 12+10*46
        layout[table+4:table+7] = bytes((40, 28, 0))
        layout[table+14:table+17] = bytes((40 | 128, 29, 8 if bits & 1 else 4))
        layout[table+19] = 47
        files[name] = layout
    return seal(data, files)


def clips(turn):
    result = [(272, 159)]
    for i in range(4):
        t = 302+130*i
        result.extend(((t, 162 if i < 2 else 160), (t+6, 163 if i < 2 else 161),
                       (t+31, 159)))
    for i in range(4):
        t = 822+130*i
        result.extend(((t, turn), (t+24, 159)))
    return result+[(1292, 12), (1402, 166), (1432, 12)]


def check(root, run, bits, ffmpeg):
    lab, seed = 'ABCD'[bits], 'UVYZ'[bits]
    on = bits & 1
    verify_recovery(root, run, lab, root/f'table2856{seed}', *table_fixture(root, bits), count=2)
    base = root/f'azdense{lab}'
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 1500]
    if [r[3] for r in rows] != list(range(1500)):
        raise ValueError(f'{trace} incomplete capture')
    changes = [(t, rows[t][31]) for t in range(201, 1500) if rows[t][31] != rows[t-1][31]]
    if changes != clips(164 if bits < 2 else 165):
        raise ValueError(f'{trace} player clips {changes}')
    route, errors = [], []
    for t in range(200, 1500):
        r = rows[t]
        if (r[0] != bits+4 or r[2] or not r[8] or not r[10] or r[27] != 0x29f0
                or r[46] >> 24 != 22 or bool(r[18]) != (run == 2856)):
            raise ValueError(f'{trace} scene or table at {t}')
        picked = t >= 1404
        if r[48:51] != ((4, 0xfff8, 0x7ffe) if picked else (0, 0xfffc, 0x2c17)):
            raise ValueError(f'{trace} transfer at {t}')
        if bool(r[20]) != (t < 1411) or (1404 <= t < 1411 and r[26] != 6):
            raise ValueError(f'{trace} shrink at {t}')
        if r[32] != (on and not picked) or (run == 2856 and r[51]):
            raise ValueError(f'{trace} activation at {t}')
        end = min(100, max(0, (1413-t)*10)) if on else 0
        if point(r, 36)[0] != end:
            raise ValueError(f'{trace} light fade at {t}')
        if picked:
            continue
        if r[63] != 0x2c17 or r[24:27] != (on, on, 2) or point(r, 21)[1] != 136:
            raise ValueError(f'{trace} lantern at {t}')
        # Rotate the initial (-16,+16) local offset around the table.
        angle = r[29]*pi/32768
        x, z = r[60]/100, r[62]/100
        tx, ty, tz = point(r, 11)
        if ty != 112:
            raise ValueError(f'{trace} support height at {t}')
        errors.append(max(abs(x-(tx-16*cos(angle)+16*sin(angle))),
                          abs(z-(tz+16*cos(angle)+16*sin(angle)))))
        if run == 2857 and (r[58] != 11200 or r[61] != 13600):
            raise ValueError(f'{trace} model height at {t}')
        if on:
            expected = (x, 160, z)
            if (r[55] != 11 or any(abs(a-b) > .001 for a, b in zip(point(r, 33), expected))
                    or any(abs(v-.32) > 1e-6 for v in point(r, 38))):
                raise ValueError(f'{trace} light pivot or tint at {t}')
        route.append((*r[5:8], r[9], r[29], r[30], r[31], r[57], r[59], r[60], r[62]))
    if max(errors) > .02:
        raise ValueError(f'{trace} offset from rotated support {max(errors)}')
    for i, z in enumerate((928, 896, 864, 896, 928)):
        if point(rows[250+130*i], 11) != (1312, 112, z):
            raise ValueError(f'{trace} support step {i}')
    for i in range(1, 5):
        target = (i*16384*(1 if bits < 2 else -1)) % 65536
        stop = rows[730+130*i]
        if stop[29] != target or stop[37] != target:
            raise ValueError(f'{trace} turn {i}')
    ticks = [t+j for t in (308, 438, 568, 698, 822, 952, 1082, 1212, 1402)
             for j in range(-1, 31)]
    ticks.extend((1248, 1460))
    bright = {}
    for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, ticks):
        # Count near-white pixels across the table, excluding the sky and UI.
        bright[t] = int((frame[35:105, 120:285].min(axis=2) >= 230).sum())
    print(run, lab, 'offset', round(max(errors), 5), 'bright', *(bright[t] for t in (320, 829, 1248, 1460)))
    return route, bright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    reference = {}
    for run in (2856, 2857):
        for bits in range(4):
            route, bright = check(args.root, run, bits, args.ffmpeg)
            if bits % 2 == 0:
                dark = bright
            elif (any(bright[t]-dark[t] < 25 for t in (320, 829, 1248))
                  or abs(bright[1460]-dark[1460]) > 5):
                raise ValueError(f'{run} {bits} visible switch or pickup mismatch')
            if reference.setdefault(bits//2, route) != route:
                raise ValueError(f'{run} {bits} power or lighting path altered movement')


if __name__ == '__main__':
    main()
