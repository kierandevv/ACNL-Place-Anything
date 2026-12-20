"""Check dense standard-pool approaches and optional private Azahar video."""
import argparse
from pathlib import Path
import subprocess

from check_cluster_walk import check_recovery, pos, ROW
from check_walk_turns import turn_metrics


def read_walk(root, run, town):
    records = check_recovery(root, run, town)
    mode = 'ABCDUVYZ'.index(town)
    raw = root/f'azdense{town}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(raw.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff][:4300]
    if (len(rows) != 6000 or len(play) != 4300 or
            any(r[:2] != (mode, t) for t, r in enumerate(rows)) or
            any(r[2] or r[3] != t or r[60] >> 31 or r[60] & (1 << 15) for t, r in enumerate(play)) or
            any(r[15] != 376*1024 or r[14] < 384*1024 or r[63] < 128*1024
                for r in play[1260:]) or
            b'unmapped' in (root/f'wall{run}{town}.log').read_bytes().lower()):
        raise ValueError(f'Invalid capture R{run} {town}')
    phases = list(turn_metrics(run, mode, town, play, records))
    if (any(play[t][9].bit_count() != 32 for t in range(1440, 3540, 190)) or
            any(p[6] or any(p[7:10]) for p in phases) or phases[-1][5]):
        raise ValueError(f'Unstable route {town} {phases}')
    return play, phases


def fan_pixels(movie, ffmpeg, targets):
    """First dumped frame for each game update, selected by the lower screen."""
    import numpy as np

    cmd = [ffmpeg, '-loglevel', 'error', '-i', str(movie), '-ss', '48',
           '-map', '0:v', '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24',
           '-f', 'rawvideo', 'pipe:1']
    samples = {}
    wanted = {t + delta for t in targets for delta in range(-4, 2)}
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            while wanted:
                data = proc.stdout.read(400*480*3)
                if len(data) != 400*480*3:
                    raise ValueError(f'Missing video updates {wanted} in {movie}')
                frame = np.frombuffer(data, dtype='u1').reshape(480, 400, 3)
                cells = frame[247:251, 50:210, 1].reshape(4, 16, 10)[:, :, 2:8]
                bits = cells.mean(axis=(0, 2)) > 127
                word = sum(1 << i for i, high in enumerate(bits) if high)
                t = word & 8191
                if word >> 13 != 5 or t not in wanted:
                    continue
                red, green, blue = frame[50:68, :24].astype(int).transpose(2, 0, 1)
                samples[t] = int(((green-red > 40) & (green-blue > 30)).sum())
                wanted.remove(t)
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()
    return [[samples[t+d] for d in range(-4, 2)] for t in targets]


def check_fan(root, ffmpeg, town, control, trial, before, after):
    # Record 12 is the west fan. Match video to actual first matrices.
    def starts(rows):
        return [t for t in range(70, 3540)
                if rows[t][10] & 4096 and not rows[t-1][10] & 4096]
    targets, early = starts(before), starts(after)
    if len(targets) != 7 or any(t-u not in (8, 9) for t, u in zip(targets, early, strict=True)):
        raise ValueError(f'Unexpected fan setup {targets} {early}')
    if ffmpeg:
        old, new = [fan_pixels(root/f'azdense{town}/turn{v}.mkv', ffmpeg, targets)
                    for v in (control, trial)]
        for t, a, b in zip(targets, old, new, strict=True):
            if (any(a[:4]) or a[4] < 150 or b[0] or b[1] < 10 or
                    any(x >= y for x, y in zip(b, b[1:])) or abs(a[5]-b[5]) > 15):
                raise ValueError(f'Fan entry mismatch at {t}: {a} {b}')
            print('Fan', t, a, b)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Decode the private lower-screen markers and compare fan pixels')
    args = parser.parse_args()
    totals = [0]*4
    for town, control, trial in (
            ('A', 2736, 2738), ('B', 2737, 2739), ('C', 2737, 2739), ('D', 2736, 2738),
            ('U', 2734, 2735), ('V', 2737, 2739), ('Y', 2737, 2739), ('Z', 2736, 2735)):
        before, old = read_walk(args.root, control, town)
        after, new = read_walk(args.root, trial, town)
        if any(pos(x) != pos(y) for x, y in zip(before, after, strict=True)):
            raise ValueError(f'Unmatched player path {town}')
        for t in (390, 810, 1230):
            east = (t//420 + 'ABCDUVYZ'.index(town)) % 2 == 0
            x = pos(after[t])[0]
            if not (x > 1580 if east else x < 900):
                raise ValueError(f'Missed straight endpoint {town} {t}')
        for x, y in zip(old, new, strict=True):
            if y[4] < x[4] or any(b > a for a, b in zip(x[5:], y[5:], strict=True)):
                raise ValueError(f'Coverage regression {town} {x} {y}')
        if any(new[1][7:11]) or new[1][11] >= old[1][11]:
            raise ValueError(f'Unexpected turn coverage {town}')
        if town in 'AU':
            check_fan(args.root, args.ffmpeg, town, control, trial, before, after)
        if town == 'Z':
            other, _ = read_walk(args.root, 2734, town)
            if pos(other[390])[0] < 900 or pos(before[390])[0] >= 900:
                raise ValueError('Expected short west leg in excluded control')
        counts = old[1][-2:] + new[1][-2:]
        print(town, 'turn gaps before and after', counts)
        totals = [a+b for a, b in zip(totals, counts, strict=True)]
    print('Total turn gaps at three and four tiles', totals)


if __name__ == '__main__':
    main()
