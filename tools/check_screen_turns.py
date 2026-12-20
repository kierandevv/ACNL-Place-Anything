"""Check dense standard-pool approaches and optional private Azahar video."""
import argparse
from pathlib import Path
import subprocess

from check_cluster_walk import check_recovery, distance, pos, ROW
from check_stream_order import devices_match
from check_walk_turns import turn_metrics


def check_reversals(play, run, town):
    # Cover deceleration (4100–4149) as well as rapid input and rest.
    # A removal during this interval is still a replacement cost.
    east = town in 'ACUY'
    delayed = run == 2740 and east
    first, second = (4104, 4106) if delayed else (3572, 3600)
    expected = [(first, 13, 39), (second, 18, 47)] if east else []
    transitions = []
    previous = play[3539][6] | play[3539][8] << 32
    for t in range(3540, 4300):
        row = play[t]
        live = row[6] | row[8] << 32
        dropped = previous & ~live
        if dropped:
            outgoing = (row[62] >> 16 & 255) - 1
            incoming = row[62] >> 8 & 255
            if (not row[62] >> 31 or outgoing < 0 or dropped != 1 << outgoing or
                    live & (1 << incoming)):
                raise ValueError(f'Untracked removal {run} {town} {t}')
            transitions.append((t, outgoing, incoming))
        drawn = row[10] | row[11] << 32
        if t >= second+2 and (live.bit_count() != 32 or drawn != live):
            raise ValueError(f'Unsettled active set {run} {town} {t}')
        previous = live
    if transitions != expected:
        raise ValueError(f'Unexpected swaps {run} {town} {transitions}')
    for t, _, incoming in transitions:
        bit = 1 << incoming
        if any(not (r[10] | r[11] << 32) & bit for r in play[t+2:]):
            raise ValueError(f'Incoming record did not stay visible in matrix trace {town} {incoming}')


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
    # Test the whole approach, including the period between turn targets.
    # Table i owns records 4+2*i and 5+2*i in these fixtures.
    near = 0
    for row in play[70:]:
        x, z = (int(a//32) for a in pos(row))
        mask = 0
        for i in range(4):
            if distance(records[i], x, z) <= 4:
                mask |= (1 << i) | (3 << (4+2*i))
        if mask:
            near += 1
            if row[10] & mask != mask or not devices_match(row, mask, records):
                raise ValueError(f'Table group mismatch {run} {town} {row[3]}')
    if near == 0:
        raise ValueError('No nearby tables')
    check_reversals(play, run, town)
    phases = list(turn_metrics(run, mode, town, play, records))
    if (any(play[t][9].bit_count() != 32 for t in range(1440, 3540, 190)) or
            any(p[6] or any(p[7:10]) for p in phases) or phases[-1][5]):
        raise ValueError(f'Unstable route {town} {phases}')
    return play, phases


def marked_frames(movie, ffmpeg, wanted, *, skip_seconds=48):
    """First dumped frame for each requested update, selected by the lower screen."""
    import numpy as np

    cmd = [ffmpeg, '-loglevel', 'error', '-i', str(movie), '-ss', str(skip_seconds),
           '-map', '0:v', '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24',
           '-f', 'rawvideo', 'pipe:1']
    wanted = set(wanted)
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
                yield t, frame
                wanted.remove(t)
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()


def edge_pixels(movie, ffmpeg, targets):
    wanted = {t + delta for t in targets for delta in range(-4, 3)}
    samples = {}
    for t, frame in marked_frames(movie, ffmpeg, wanted):
        red, green, blue = frame[50:68, :24].astype(int).transpose(2, 0, 1)
        fan = int(((green-red > 40) & (green-blue > 30)).sum())
        # The two east cushions cross at different heights.
        edge = frame[:172, 376:].astype(int)
        cream = (edge[:, :, 0]-edge[:, :, 2] > 15) & (edge[:, :, 0] > 180)
        samples[t] = (fan, int(cream[84:105].sum()), int(cream[143:172].sum()))
    return samples


def starts(rows, record):
    field, bit = 10 + record//32, 1 << (record % 32)
    return [t for t in range(70, 3540)
            if rows[t][field] & bit and not rows[t-1][field] & bit]


def check_entries(root, ffmpeg, town, control, trial, before, after):
    # Reference each window to the original first matrix, using both videos
    # at exactly those updates. Only A and U have a matched west fan test.
    fans = starts(before, 12) if town in 'AU' else []
    if fans:
        early = starts(after, 12)
        if len(fans) != 7 or any(t-u not in (8, 9) for t, u in zip(fans, early, strict=True)):
            raise ValueError(f'Unexpected fan setup {fans} {early}')
    cushions = starts(before, 36)
    early = starts(after, 36)
    if (len(cushions) != (8 if town in 'AU' else 7) or
            any(not 7 <= t-u <= 10 for t, u in zip(cushions, early, strict=True)) or
            starts(before, 44) != [t+2 for t in cushions] or
            starts(after, 44) != [t+2 for t in early]):
        raise ValueError(f'Unexpected cushion setup {cushions} {early}')
    if not ffmpeg:
        return
    old, new = [edge_pixels(root/f'azdense{town}/turn{v}.mkv', ffmpeg, fans + cushions)
                for v in (control, trial)]
    for t in fans:
        a, b = [[frames[t+d][0] for d in range(-4, 2)] for frames in (old, new)]
        if (any(a[:4]) or a[4] < 150 or b[0] or b[1] < 10 or
                any(x >= y for x, y in zip(b, b[1:])) or abs(a[5]-b[5]) > 15):
            raise ValueError(f'Fan entry mismatch at {t}: {a} {b}')
    for t in cushions:
        # The upper cushion peaks before the lower one enters. Confirm
        # gradual entry and convergence after the old build catches up.
        for channel, end in ((1, t), (2, t+2)):
            a, b = [[frames[end+d][channel] for d in range(-4, 1)] for frames in (old, new)]
            if (a[-2] or a[-1] < 200 or b[-2] < 250 or abs(a[-1]-b[-1]) > 20 or
                    not (b[0] < b[1] < b[2] if channel == 1 else b[2] < b[3] < b[4])):
                raise ValueError(f'Cushion entry mismatch {town} {end}: {a} {b}')
    print(town, 'Video passes', len(fans), 'west fan,', len(cushions), 'east cushion pairs')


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
        if town in 'ADUZ':
            check_entries(args.root, args.ffmpeg, town, control, trial, before, after)
        if town in 'ADUZ':
            delayed, probe = read_walk(args.root, 2740, town)
            if any(pos(x) != pos(y) for x, y in zip(after, delayed, strict=True)):
                raise ValueError(f'Unmatched crossing delay trial {town}')
            if town in 'AU' and (new[2][11], probe[2][11]) != (3, 38):
                raise ValueError(f'Expected four-tile regression on delay {town}')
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
