"""Check wide moving switches with indoor and unlit EUR WA Azahar controls."""
import argparse
from pathlib import Path

from check_spaced_lights import ITEMS, ROW, marked_frames, point, shade, spaced, verify_recovery


def route(root, run, lab):
    index = 'ABCDUVYZ'.index(lab)
    case = index % 4
    wall = case >= 2
    data, files = spaced(root, case)
    verify_recovery(root, run, lab, root/f'wide6129{lab}', data, files, count=3 if wall else 2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1110]
    if [r[3] for r in rows] != list(range(1110)):
        raise ValueError(f'{run} {lab} incomplete')
    for t in range(190, 1110):
        r = rows[t]
        cycle, j = divmod(t-465, 240)
        start = 31+4*cycle if wall else 3+7*cycle
        steps = 12 if run == 6135 else 25
        held = int(t >= 220 and (t-220) % 120 < 4)
        if cycle >= 0 and start <= j < start+2*steps:
            held = 0x40000000 if j < start+steps else 0x80000000
        contact = 230 if wall else 225
        on = int(t >= contact and (t-contact) % 240 < 120)
        if (r[:3] != (index, rows[0][1]+t, 0 if index >= 4 else 3)
                or r[4] != held or r[46] >> 24 != 22 or not r[10] or not r[20]
                or r[14:17] != (1, 1, 2) or r[24:27] != (on, on, 2) or r[54] != ITEMS[case]):
            raise ValueError(f'{run} {lab} scene at {t}')
    return rows


def compare(root, case):
    room, town = 'ABCD'[case], 'UVYZ'[case]
    old, dark, new = [route(root, r, town) for r in (6132, 6133, 6134)]
    # The long indoor wall path hits the edge of the room. Use the
    # shorter paired path for locomotion, keeping the long lighting run.
    if case >= 2:
        indoor, outside = [route(root, 6135, lab) for lab in (room, town)]
        offset = (992, 112, 640)
    else:
        indoor, outside = route(root, 6132, room), new
        offset = (1088, 112, 608)
    for t in range(190, 1110):
        a, b, c = old[t], dark[t], new[t]
        left, right = indoor[t], outside[t]
        if (not shade(a) == shade(b) == shade(c) == shade(left) == shade(right)
                or left[9] != right[9] or left[31] != right[31]
                or any(abs(x+d-y) > .001 for x, d, y in zip(point(left, 5), offset, point(right, 5)))):
            raise ValueError(f'{town} indoor comparison at {t}')
        if (not a[5:8] == b[5:8] == c[5:8] or not a[9] == b[9] == c[9]
                or not a[31:37] == b[31:37] == c[31:37] or not c[32]
                or a[38:45] != b[38:45]):
            raise ValueError(f'{town} route or control at {t}')
        for start in (728, 975):
            if case == 1 and start <= t < start+11:
                # Residual attenuation comes from the last visible frame.
                full = .32*(1+point(old[start-2], 56)[1])
                loss = 1-point(old[start-1], 38)[0]/full
                ratio = 1-loss*(start+11-t)/12
                if any(abs(y-x*ratio) > .00001 for k in (38, 42)
                       for x, y in zip(point(a, k), point(c, k))):
                    raise ValueError(f'desk light recovery at {t}')
                break
        else:
            if a[38:45] != c[38:45]:
                raise ValueError(f'{town} unexpected change at {t}')
    print(town, 'route, switch, shade, pivot and colour passed')


def snow(root, ffmpeg):
    ticks = (727, 728, 974, 975)
    def patch(run):
        path = root/f'azdenseV/turn{run}.mkv'
        return {t: f[115:135, 243:263, 0].mean() for t, f in marked_frames(path, ffmpeg, ticks)}

    old, dark, new = map(patch, (6132, 6133, 6134))
    for t in (728, 975):
        before, after = [abs((v[t]-dark[t])-(v[t-1]-dark[t-1])) for v in (old, new)]
        if before < 10 or after >= before/2:
            raise ValueError(f'Unexpected crossing at {t}')
        print(f'{t} red step {before:.2f} -> {after:.2f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for index in range(4):
        compare(args.root, index)
    snow(args.root, args.ffmpeg)
