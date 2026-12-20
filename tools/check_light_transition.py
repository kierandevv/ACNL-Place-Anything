"""Compare adjacent lit furniture on two opposite EUR WA walking passes."""
import argparse
from pathlib import Path

from check_cluster_walk import ROW, verify_recovery
from check_paired_lights import fixture, point
from check_screen_turns import marked_frames


def route(root, run, bits):
    lab = 'ABCD'[bits]
    seed = 'UVYZ'[bits]
    verify_recovery(root, run, lab, root/f'pair2768{seed}', *fixture(root, bits), count=2)
    trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 800]
    if [r[3] for r in rows] != list(range(800)):
        raise ValueError(f'{trace} missing samples')
    poses = []
    for t, row in enumerate(rows[50:], 50):
        poses.append((*row[5:8], row[9], *row[30:32]))
        if (row[:3] != (4+bits, rows[0][1]+t, 0) or row[46] >> 24 != 22
                or not row[8] or row[32] != bool(bits)):
            raise ValueError(f'{trace} scene at {t}')
        for k, start in enumerate((10, 20)):
            on = (bits >> k) & 1
            if (not row[start] or point(row, start+1) != (1360, 112, 912+32*k)
                    or row[start+4:start+7] != (on, on, 2)):
                raise ValueError(f'{trace} actor at {t}')
        if not bits:
            continue
        if row[54:57] != (11, 11, 9):
            raise ValueError(f'{trace} light sets at {t}')
        expected = (.32*bits.bit_count(), .16*(bits & 1), 0)
        if not all(abs(a-b) < 1e-6 for a, b in zip(point(row, 38), expected)):
            raise ValueError(f'{trace} colour at {t}')
        if bits == 3:
            south = point(row, 5)[2] > 928
            if south != (197 <= t < 365):
                raise ValueError(f'{trace} changed crossing at {t}')
            duration = 1 if run == 2820 else 12
            sign = min(1, max(0, (t-196)/duration), max(0, (364+duration-t)/duration))
        else:
            sign = bits-1
        x, y, z = point(row, 33)
        if (x, y) != (1360, 136) or abs(z-(912+32*sign)) > .001:
            raise ValueError(f'{trace} origin at {t}')
    return poses


def ground(root, run, lab, ffmpeg):
    # Fixed screen crops below the sign at each crossing. Subtract a walk
    # with both switches off to control for the camera tracking the player.
    movie = root/f'azdense{lab}/turn{run}.mkv'
    ticks = [t+j for t in (197, 365) for j in range(-2, 15)]
    values = {}
    for t, frame in marked_frames(movie, ffmpeg, ticks):
        y = 189 if t < 300 else 174
        values[t] = frame[y:y+20, 220:280, 0].mean()
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    peaks = {}
    reference = None
    for run in (2820, 2821, 2825):
        for bits in range(4):
            poses = route(args.root, run, bits)
            if reference is None:
                reference = poses
            elif poses != reference:
                raise ValueError(f'Walk changed in {run} combination {bits}')
        dark = ground(args.root, run, 'A', args.ffmpeg)
        lit = ground(args.root, run, 'D', args.ffmpeg)
        signal = {t: lit[t]-dark[t] for t in lit}
        for crossing in (197, 365):
            jumps = [abs(signal[t]-signal[t-1]) for t in range(crossing-1, crossing+15)]
            peak = max(jumps)
            if run == 2820:
                peaks[crossing] = peak
            elif not (peak < 6 and peak < peaks[crossing]/4):
                raise ValueError(f'Large lighting step at {crossing}')
            print(run, crossing, 'peak red step', round(peak, 2))


if __name__ == '__main__':
    main()
