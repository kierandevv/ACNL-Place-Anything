"""Check 32 active lanterns during repeated turns in private EUR WA Azahar runs."""
import argparse
from math import dist
from pathlib import Path
from statistics import median

from check_lantern_cluster import ROW, cluster, marked_frames, point, verify_recovery


def check(root, run, bits, ffmpeg):
    lab = 'ABCD'[bits]
    seed = 'UVYZ'[bits]
    verify_recovery(root, run, lab, root/f'many2785{seed}', *cluster(root, bits), count=32)
    base = root/f'azdense{lab}'
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 1320]
    if [r[3] for r in rows] != list(range(1320)):
        raise ValueError(f'{trace} incomplete walk')
    ready = next(r[3] for r in rows if r[13] == 0xffffffff)
    mask = 0x55555555 * bits
    light_set = 11 if bits else 9
    hour, peak = (8, .4) if run == 2824 else (22, .8)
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
        if bits:
            for start, value in ((38, peak), (42, peak/4)):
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
        if (origins[0][0] != (1360 if bits == 1 else 1296) or min(z) > 860 or max(z) < 980 or z[-1] != 880
                or (run != 2822 and (step > 4 or any(p[0] != origins[0][0] for p in origins)))):
            raise ValueError(f'{trace} point path, peak step {step}')
    frames = sum(1 for _ in marked_frames(base/f'turn{run}.mkv', ffmpeg, range(60, 1320)))
    print(run, lab, ready, crossings, lateral, round(step, 2), next(iter(blocks)),
          round(median(intervals), 3), round(max(intervals), 3), round(max(ordinary), 3), frames)
    return route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--run', type=int, choices=(2822, 2823, 2824))
    args = parser.parse_args()
    print('run lab ready crossings lateral peak-step blocks median-ms max-ms nonflush-max-ms marked')
    reference = None
    for run in ([args.run] if args.run else (2822, 2823, 2824)):
        for bits in range(4):
            route = check(args.root, run, bits, args.ffmpeg)
            if reference is None:
                reference = route
            elif route != reference:
                raise ValueError(f'Path or animation differs in {run} combination {bits}')


if __name__ == '__main__':
    main()
