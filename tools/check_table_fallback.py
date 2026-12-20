"""Compare wide supports in the 784 / 240 KiB configuration."""
import argparse
from pathlib import Path

from check_obstacle_recovery import check, phase
from check_mixed_tables import mask, point, read_tables
from check_wide_recovery import same_route
from check_screen_turns import marked_frames


def sample(root, run, bits, label, baseline, activation=None):
    result = check(root, run, bits, None, labels=label*4, table=True, budget=(240, 148))
    rows = result[0]
    if activation is None:
        activation = (91, 96, 99, 93)[bits]
    if next(r[3] for r in rows if r[52]) != activation:
        raise ValueError(f'R{run} {label} opening changed')
    if any(a[5:8] != b[5:8] for a, b in zip(rows, baseline[0])):
        raise ValueError(f'R{run} {label} path changed')
    if next(r[3] for r in rows if r[63]) != (149, 7, 7, 169)[bits]:
        raise ValueError(f'R{run} {label} first obstacle changed')
    return result


def picture(root, run, ffmpeg):
    movie = root/f'azdenseA/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (3568, 5696, 5705, 6031, 6070)):
        lamp = (frame[:140, 263:325].max(axis=2) < 100).sum()
        tv = (frame[24:220, 100:186].max(axis=2) < 60).sum()
        if lamp < 400 or tv < 750:
            raise ValueError(f'R{run} TV or lamp region changed at {t}')


def integrated(root, bits, baseline, selected):
    label = 'ABCD'[bits]
    current = sample(root, 3740, bits, label, baseline, (91, 93, 93, 93)[bits])
    same_route(selected, current, f'240 KiB {label}')
    rows, retries, restored, phases = current
    if (retries, restored) != baseline[1:3]:
        raise ValueError(f'R3740 {label} return timing changed')
    start = (30 if bits in (0, 3) else 31, 0, 0, 0)
    cleared = (31, 0, 0, 0) if bits in (0, 3) else (30, 3 if bits == 2 else 0, 0, 0)
    if phases != (start, (30, 0, 0, 0), cleared):
        raise ValueError(f'R3740 {label} recovery regression')
    excluded = 3 << (34 if bits < 2 else 10)
    if phase(rows[420:710], excluded) != start or phase(rows[4203:]) != (31, 0, 0, 0):
        raise ValueError(f'R3740 {label} camera or post-clearance regression')
    if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in rows[2520:]):
        raise ValueError(f'R3740 {label} interrupted TV')


def moving(root, bits):
    # Native motion between two scripted placements. Missing actors
    # leave a system tick in word 57, so verify Z before reading X.
    trials = [(3732, 'ABCD', 240, 148), (3734, 'UVYZ', 204, 180)]
    if bits == 0:
        trials.extend([(3742, 'U', 204, 180), (3750, 'U', 204, 180)])
    if bits == 3:
        trials.extend([(3712, 'CCCC', 240, 148), (3718, 'VVVV', 240, 148)])
    for run, labels, size, pressure in trials:
        label = labels[bits]
        table = size == 240
        target = (34 if bits < 2 else 10) if table else 20
        x, z, width = (42, 37 if bits < 2 else 25, 2) if table else (39, 31, 1)
        expected = (3 if table else 1) << target
        rows, links, walk, seen = read_tables(root, run, bits, label, 784, size, pressure)
        if not links or seen != 48 or walk[3] or any(r[56] & 255 == 53 for r in rows):
            raise ValueError(f'Unexpected moving-ball result {label}')
        missing = next((r[3] for r in rows if not r[58]), None)
        expected_loss = {(3742, 'U'): 3262, (3750, 'U'): 98, (3732, 'B'): 3884,
                         (3734, 'V'): 333, (3734, 'Z'): 147}.get((run, label))
        if missing != expected_loss:
            raise ValueError(f'Unexpected ball lifetime {label}')
        for r in rows:
            for offset in (57, 59):
                if not r[offset+1]:
                    continue
                bx, bz = point(r, offset)[:2]
                if (x <= bx//32 < x+width and z <= bz//32 < z+width
                        and mask(r, 10) & expected):
                    raise ValueError(f'Occupied target at {label} {r[3]}')
        first = next(r[3] for r in rows if mask(r, 10) & expected)
        ready = next(r[3] for r in rows if mask(r, 19) & mask(r, 25) & expected == expected)
        if run in (3712, 3718):
            moved = next(r[3] for r in rows[4200:] if r[57:61] != rows[4200][57:61])
            if moved != {3712: 6099, 3718: 5531}[run] or ready != 4389:
                raise ValueError(f'R{run} late movement changed')
        if run == 3750 and (first, ready) != (100, 101):
            raise ValueError('Unexpected early return on U')
        if label == 'B':
            departure = next(r[3] for r in rows if r[58] and point(r, 57)[0] >= 44*32)
            if (departure, first, ready) != (2388, 2392, 2395):
                raise ValueError('Table did not follow moving snowball clearance')
        if (run, label) in ((3734, 'V'), (3742, 'U')) and (first, ready) != (missing, missing+1):
            raise ValueError('Floor item did not follow loss of the obstacle')


def main(root, ffmpeg):
    for bits in range(4):
        moving(root, bits)
        baseline = check(root, 3184, bits, None)
        if bits in (0, 3):
            first = 3684 if bits == 0 else 3708
            selected = sample(root, first, bits, 'A', baseline)
            for i, label in enumerate('BCDUVYZ', 1):
                if first+2*i in (3712, 3718):  # checked separately in moving()
                    continue
                sample(root, first+2*i, bits, label, baseline)
        else:
            for i, pair in enumerate(('AB', 'CD', 'UV', 'YZ')):
                sample(root, 3700+2*i, bits, pair[bits-1], baseline)
                trial = sample(root, 3724+2*i, bits, pair[bits-1], baseline, 93)
                if i == 2:
                    selected = trial
        integrated(root, bits, baseline, selected)
        same_route(check(root, 3676, bits, None, budget=(204, 180)),
                   check(root, 3758 if bits == 0 else 3742, bits, None, budget=(204, 180)), f'204 KiB {bits}')
        same_route(check(root, 3592, bits, None, table=True, budget=(208, 176)),
                   check(root, 3744, bits, None, table=True, budget=(208, 176)), f'208 KiB {bits}')
        check(root, 3746, bits, ffmpeg, table=True, budget=(240, 148))
    if ffmpeg:
        for run in (3184, 3740):
            picture(root, run, ffmpeg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
