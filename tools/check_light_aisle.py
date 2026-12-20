"""Check 32 active lanterns during repeated turns in private EUR WA Azahar runs."""
import argparse
from math import dist
from pathlib import Path
from statistics import median

from check_lantern_cluster import ROW, cluster, marked_frames, point, verify_recovery


def check_points(run, bits, row, prev, peak):
    if (not row[15] or not row[16] or row[15] == row[16] or row[8] != row[16]
            or any(row[k] != prev[k]+1 for k in (17, 18))):
        raise ValueError('Missing point process')
    other = bool(bits) and not (run == 2837 and bits == 1)
    if row[19] != other or row[26] != (11 if other else 9):
        raise ValueError('Secondary activation or mask')
    if not bits:
        return peak
    x, y, z = point(row, 33)
    xx, yy, zz = point(row, 20)
    if run != 2837:
        expected = {1: (1264, 1360), 2: (1296, 1392), 3: (1296, 1360)}
        if (x, xx) != expected[bits] or y != 136 or yy != y or z != zz:
            raise ValueError('Unexpected aisle partition')
    if run in (2841, 2842, 2843):
        peak *= .5+.5*((xx-x)/100)**2
    if other and any(abs(v-peak)>1e-6 for v in point(row, 23)):
        raise ValueError('Secondary diffuse peak')
    return peak


def check(root, run, bits, ffmpeg):
    lab = 'ABCD'[bits]
    seed = 'UVYZ'[bits]
    # A snowball occupied site 21 in the initial daylight D walk.
    if run == 2842 and bits == 3:
        run = 2843
    verify_recovery(root, run, lab, root/f'many2785{seed}', *cluster(root, bits), count=32)
    base = root/f'azdense{lab}'
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 1320]
    if [r[3] for r in rows] != list(range(1320)):
        raise ValueError(f'{trace} incomplete walk')
    registry = run in (2887, 2888)
    if run == 2888:
        control = trace.with_name('Pa2887.bin')
        before = [r for r in ROW.iter_unpack(control.read_bytes()) if r[3] < 1320]
    ready = next(r[3] for r in rows if r[13] == 0xffffffff)
    mask = 0x55555555 * bits
    light_set = 11 if bits else 9
    hour, peak = (8, .4) if run in (2824, 2842, 2843) else (22, .8)
    route = []
    origins = []
    blocks = set()
    intervals = []
    ordinary = []
    for t in range(60, 1320):
        row = rows[t]
        if (row[:3] != (bits+4, rows[0][1]+t, 0) or row[46] >> 24 != hour
                or row[10:15] != (0xffffffff, mask, mask, 0xffffffff, 0)):
            raise ValueError(f'{trace} scene, lantern or duplicate at {t}')
        if not row[8] or row[32] != bool(bits) or row[54:56] != (light_set, light_set):
            raise ValueError(f'{trace} light at {t}')
        if registry:
            counts = tuple(row[k]-rows[t-1][k] for k in (61, 62, 63))
            baseline = (528, mask.bit_count(), 1)
            if counts != (baseline if run == 2887 else (32, int(bool(bits)), 1)):
                raise ValueError(f'{trace} registry, palette and pass counts {counts} at {t}')
            if run == 2888:
                old = before[t]
                if (row[5:8] != old[5:8] or row[9:15] != old[9:15] or row[30:45] != old[30:45]
                        or row[54:57] != old[54:57] or row[58:61] != old[58:61]):
                    raise ValueError(f'{trace} changed motion, light or memory at {t}')
        paired = 2837 <= run <= 2843
        expected = check_points(run, bits, row, rows[t-1], peak) if paired else peak
        if bits:
            for start, value in ((38, expected), (42, expected/4)):
                if not all(abs(v-value) < 1e-6 for v in point(row, start)):
                    raise ValueError(f'{trace} intensity at {t}')
        route.append((*point(row, 5), row[9], row[30], row[31]))
        origins.append(point(row, 33))
        if t % 60 == 0:
            blocks.add(row[58:61])
        elapsed = ((row[57]-rows[t-1][57]) & 0xffffffff)/268123.48
        intervals.append(elapsed)
        # The diagnostic writer flushes after zero-based ticks 19, 39, ...
        if row[1] % 20:
            ordinary.append(elapsed)

    crossings = sum((a[2] > 928) != (b[2] > 928) for a, b in zip(route, route[1:]))
    if ready != 35 or crossings != 18 or len(blocks) != 1 or not all(next(iter(blocks))):
        raise ValueError(f'{trace} crossings {crossings}, largest blocks {blocks}')
    lateral = sum((a[0] > 1328) != (b[0] > 1328) for a, b in zip(origins, origins[1:]))
    step = max(dist(a, b) for a, b in zip(origins, origins[1:]))
    if lateral != (18 if run == 2822 and bits == 3 else 0):
        raise ValueError(f'{trace} unexpected lateral changes {lateral}')
    if bits:
        z = [p[2] for p in origins]
        start_x = (1264 if 2839 <= run <= 2843 else 1360) if bits == 1 else 1296
        if (origins[0][0] != start_x or min(z) > 860 or max(z) < 980 or z[-1] != 880
                or (run != 2822 and (step > 4 or any(p[0] != origins[0][0] for p in origins)))):
            raise ValueError(f'{trace} point path, peak step {step}')
    frames = 0
    bright = pixels = 0
    for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, range(60, 1320)):
        frames += 1
        if bits == 3 and 150 <= t <= 180 and t % 2 == 0:
            patch = frame[120:140, 153:220]
            bright += int(((patch >= 250).sum(axis=2) >= 2).sum())
            pixels += patch.shape[0]*patch.shape[1]
    if pixels:
        print(run, 'centre patch, pixels with two channels >= 250 (%)', round(100*bright/pixels, 3))
        if run == 2841 and bright:
            raise ValueError('Unexpected clipping in centre of night aisle')
    print(run, lab, ready, crossings, lateral, round(step, 2), next(iter(blocks)),
          round(median(intervals), 3), round(max(intervals), 3), round(max(ordinary), 3), frames)
    return route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--run', type=int, choices=(2822, 2823, 2824, 2837, 2839, 2841, 2842))
    parser.add_argument('--pair', action='store_true', help='check both light groups against the original route')
    parser.add_argument('--registry', action='store_true', help='compare single-point registry and palette reads')
    args = parser.parse_args()
    print('run lab ready crossings lateral peak-step blocks median-ms max-ms nonflush-max-ms marked')
    reference = None
    runs = (2823, 2837, 2839, 2841, 2842) if args.pair else (2822, 2823, 2824)
    if args.registry:
        runs = (2887, 2888)
    for run in ([args.run] if args.run else runs):
        for bits in range(4):
            route = check(args.root, run, bits, args.ffmpeg)
            if reference is None:
                reference = route
            elif route != reference:
                raise ValueError(f'Path or animation differs in {run} combination {bits}')


if __name__ == '__main__':
    main()
