"""Compare aligned openings to total free space in the private 760 KiB captures."""
import argparse
from pathlib import Path

from check_mixed_tables import mask, read_tables
from check_obstacle_recovery import phase
from check_table_visitors import picture, trial
from check_screen_turns import marked_frames


def measure(root, bits):
    prior = 3820 if bits < 2 else 3822
    index = bits % 2
    before = trial(root, prior, index)[0]
    rows = trial(root, prior+8, index)[0]
    for old, new in zip(before, rows):
        if (old[5:8] != new[5:8] or old[10:13] != new[10:13] or old[17:27] != new[17:27]
                or old[56] != new[56] or (old[3] >= 110 and old[50:53] != new[50:53])):
            raise ValueError(f'Route {bits} changed at {new[3]}')
    refused = [r for r in rows if r[56] & 255 == 53]
    if len(refused) != (163, 220, 176, 218)[bits]:
        raise ValueError('Unexpected refusal count')
    for r in refused:
        if (r[13] < r[51] or r[8] < r[52] or max(r[51:53]) >= 96000
                or r[14] > r[51] or r[9] > r[52] or r[13]+r[8] < 192000
                or r[59:61] != (284368, 103732) or r[50] != 154784):
            raise ValueError(f'Route {bits} unexpected opening at {r[3]}')
    if bits == 1:
        loss = rows[5667]
        if (loss[13:15], loss[8:10], loss[51:53]) != (
                (440804, 93960), (174580, 69016), (94120, 72880)):
            raise ValueError('TV removal snapshot changed')
    return len(refused), min(r[13]+r[8] for r in refused)


def spare_trial(root, run, bits):
    label = ('UVYZ' if run % 4 else 'ABCD')[bits]
    rows, phases, ready, others = trial(root, run, bits)
    # Native snowballs covered additional records in some winter runs.
    expected = {(3836, 2): {299, 303}, (3844, 2): {261},
                (3854, 2): {297}}.get((run, bits), set())
    if not ready or others != expected:
        raise ValueError(f'R{run} {label} extra obstruction or no return')
    attempt = next(r[3] for r in rows if r[60] & 1)
    acquired = bool(rows[attempt][59])
    # Early trials create the secondary and spare in the same update.
    # A later 20 KiB NextTV allocation is part of the stage reserve.
    stage = 189748 if label == 'C' else 154784
    if rows[attempt][50] != stage:
        raise ValueError(f'R{run} {label} unexpected stage opening at allocation')
    for t, r in enumerate(rows[attempt:], attempt):
        if (r[50] < stage-20*1024 or r[50] < 128*1024 or not r[60] & 1
                or bool(r[59]) != acquired or r[59] > 102400 or (r[60] & 2 and not acquired)):
            raise ValueError(f'R{run} {label} inconsistent extra bank at {t}')
    if run == 3850 and label == 'V':
        missing = [r[3] for r in rows[2520:] if not (mask(r, 19) & mask(r, 25) & (1 << 21))]
        if missing != list(range(4003, 4014)) + list(range(5689, 5961)):
            raise ValueError('V programme readiness changed')
    if run >= 3852 and not others:
        settled = (30 if bits in (0, 3) else 31, 0, 0, 0)
        cleared = ((31 if bits in (0, 3) else 30), 3 if bits == 2 else 0, 0, 0)
        if (not acquired or phases != (settled, settled, (30, 0, 0, 0), cleared)
                or ready != (4363, 4205, 4204, 4389)[bits]):
            raise ValueError(f'R{run} {label} changed wide support return')
    return acquired, phases, bool(others)


def broadcast(root, ffmpeg):
    # Only these two captures have the same green programme. Restrict
    # the comparison to the visible strip above the nearer screen.
    for run in (3850, 3854):
        movie = root/f'azdenseV/turn{run}.mkv'
        for t, frame in marked_frames(movie, ffmpeg, (5682, 5693)):
            area = frame[12:21, 153:182].astype(int)
            green = ((area[:, :, 1] > 90) & (area[:, :, 1]-area[:, :, 0] > 12)).sum()
            if run == 3850 and t == 5693:
                if green:
                    raise ValueError('R3850 V missing screen did not reproduce')
            elif green < 120:
                raise ValueError(f'R{run} V broadcast missing at {t}')


def clear_trial(root, run, bits):
    lab = ('UVYZ' if run % 4 else 'ABCD')[bits]
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    rows, links, walk, seen = read_tables(root, run, bits, lab, 760, secondary, pressure)
    if (not links or seen != 48 or walk != (31, 10, 0, 0, 0)
            or phase(rows[110:420]) != (31, 0, 0, 0)
            or phase(rows[420:710]) != (31, 0, 0, 0)
            or any(not r[59] or r[50] < 128*1024 or r[54] < 384*1024 for r in rows[110:])
            or any(any(r[57:59]) or r[61] or r[62] for r in rows)):
        raise ValueError(f'R{run} {lab} clear walking regression')
    print(run, lab, walk)


def main(root, ffmpeg):
    totals = [measure(root, bits) for bits in range(4)]
    print('Model refusals', sum(count for count, _ in totals))
    print('Least total free', min(size for _, size in totals))
    for base in (3832, 3836, 3840, 3844, 3848, 3852, 3856, 3868, 4000):
        probes = []
        for run in (base, base+2):
            for bits in range(4):
                acquired, phases, interrupted = spare_trial(root, run, bits)
                if not interrupted:
                    probes.append((acquired, phases))
        walked = [phase for _, phases in probes for phase in phases[2:]]
        print('Trial', base, 'allocated', sum(ok for ok, _ in probes), 'of', len(probes),
              'minimum', min(p[0] for p in walked), 'gaps, refusals, TV misses',
              [sum(p[k] for p in walked) for k in (1, 2, 3)])
    for run in (3860, 3862, 3872, 3874, 4004, 4006):
        for bits in range(4):
            clear_trial(root, run, bits)
    without = [trial(root, run, bits) for run in (3864, 3866) for bits in range(4)]
    if any(others or ready is None or any(r[59] for r in rows) for rows, _, ready, others in without):
        raise ValueError('Uncontrolled two-heap comparison')
    walks = [p for _, phases, _, _ in without for p in phases[2:]]
    print('Without spare', min(p[0] for p in walks),
          [sum(p[k] for p in walks) for k in (1, 2, 3)])
    if ffmpeg:
        picture(root, 3868, ffmpeg)
        picture(root, 3848, ffmpeg)
        picture(root, 3852, ffmpeg)
        broadcast(root, ffmpeg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
