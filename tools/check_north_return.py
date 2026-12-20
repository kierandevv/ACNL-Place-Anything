"""Compare northbound turnover with the marked EUR Welcome amiibo captures."""
import argparse
from itertools import groupby
from pathlib import Path

from check_dual_tables import ROW, mask, measure, near_gaps, read_tables, verify_tv_source
from check_mixed_tables import check_saved_tables
from check_screen_turns import marked_frames


def turnover(rows, *, window=60):
    """Count each admission and short retirement, including repeated swaps."""
    previous = mask(rows[0], 10)
    retired = {}
    reloads = []
    loads = 0
    for r in rows[1:]:
        live = mask(r, 10)
        gone = previous & ~live
        new = live & ~previous
        while gone:
            bit = gone & -gone
            retired[bit] = r[3]
            gone ^= bit
        while new:
            bit = new & -new
            loads += 1
            last = retired.pop(bit, None)
            if last is not None and r[3]-last < window:
                reloads.append((bit.bit_length()-1, last, r[3]))
            new ^= bit
        previous = live
    return loads, reloads


def interrupted(root):
    for run, label, stop in ((5312, 'C', 2032), (5314, 'Y', 2084)):
        check_saved_tables(root, run, label, 2)
        path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(path.read_bytes()))
        route = [room for room, _ in groupby(rows, key=lambda r: r[2])]
        if (route != [94, 99, 0, 96, 0] or len(rows) != 8600
                or [r[3] for r in rows if r[3] < 65536] != list(range(stop))
                or any(r[4] & 8 for r in rows)):
            raise ValueError(f'R{run} changed unscheduled save')


def edge(root, run, label, ffmpeg, expected):
    movie = root/f'azdense{label}/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (4825,), skip_seconds=190):
        # Inside the game's top edge, the incoming lamp base is dark.
        # The table below it is gold. Before either appears the sky is blue.
        red, green, blue = frame[17:24, 270:281].mean(axis=(0, 1))
        if red > 145 and green > 110 and blue < 85:
            seen = 'table'
        elif red < 80 and green < 120 and blue > 150:
            seen = 'sky'
        elif 25 < red < 90 and 30 < green < 105 and 30 < blue < 105:
            seen = 'lamp'
        else:
            raise ValueError(f'R{run} unclear edge at {t}: {red}, {green}, {blue}')
        if seen != expected:
            raise ValueError(f'R{run} {label} edge shows {seen} at {t}')


# Secondary bank size, then expected lamp gaps, refusals and total admissions.
# Loading and retiring within 60 updates is a churn measure, not a time limit.
TRIALS = (
    (5272, 'C', 208, 6, 12, 148, 'table'),
    (5274, 'Y', 204, 9, 31, 151, 'sky'),
    (5304, 'C', 208, 0, 11, 150, 'lamp'),
    (5306, 'Y', 204, 3, 30, 151, 'lamp'),
    (5344, 'A', 208, 0, 11, 148, 'lamp'),
    (5346, 'U', 204, 3, 30, 151, 'lamp'),
    (5336, 'C', 208, 0, 11, 148, 'lamp'),
    (5338, 'Y', 204, 0, 29, 151, 'lamp'),
    (5368, 'C', 208, 0, 11, 148, 'lamp'),
    (5370, 'Y', 204, 0, 29, 151, 'lamp'),
)


def audit_reloads(root):
    # Saved fixture, diagnostic profile, expected admissions and short returns.
    for run, label, bits, count, short in (
            (5408, 'C', 2, 148, []),
            (5410, 'Y', 2, 150, [(16, 5256, 5259), (19, 5257, 5262)]),
            (5416, 'A', 2, 148, []),
            (5418, 'U', 2, 149, [(19, 5245, 5254)]),
            (5432, 'D', 3, 148, []), (5434, 'Z', 3, 148, []),
            (5448, 'B', 3, 148, []), (5450, 'V', 3, 148, [])):
        size = 204 if run % 4 else 208
        staggered = (run-5368) % 32 >= 16
        previous = (5384 if staggered else 5368) + run % 4
        control = ('UVYZ' if run % 4 else 'ABCD')[bits]
        ready, others, seen, phases = measure(root, run, bits)
        if others or seen != 48 or None in ready:
            raise ValueError(f'R{run} incomplete route')
        rows = read_tables(root, run, bits, label, 764, size, 384-size)[0]
        baseline = read_tables(root, previous, bits, control, 764, size, 384-size)[0]
        verify_tv_source(rows, programme=(14,))
        if turnover(rows[2519:]) != (count, short):
            raise ValueError(f'R{run} admission count or short return')
        if any(any(a[k] != b[k] for k in (4, 5, 7))
               for a, b in zip(rows, baseline, strict=True)):
            raise ValueError(f'R{run} changed route')
        end = 4620 if staggered else 4200
        if near_gaps(rows[2520:], 10, 18, end) != near_gaps(baseline[2520:], 10, 18, end):
            raise ValueError(f'R{run} changed nearby visibility')
        if run == 5410:
            if phases[-1] != (20, 3, 19, 0) or rows[5430][12].bit_count() != 32:
                raise ValueError('Y lost the recovered slot')
        elif bits == 3:
            if any(mask(r, 10) & (15 << 32) for r in rows[3570:3630]):
                raise ValueError(f'R{run} loaded the trailing row')
            if any(a[12].bit_count() != b[12].bit_count()
                   for a, b in zip(rows[2910::420], baseline[2910::420], strict=True)):
                raise ValueError(f'R{run} stop count changed')


def compare_trailing_edge(root, ffmpeg):
    # Check the outgoing lower quarter of the top screen before, during
    # and after the four avoidable loads. Allow small capture differences.
    import numpy as np

    targets = (3575, 3586, 3595, 3605, 3615, 3620, 3628, 3632)
    def capture(run):
        movie = root/f'azdenseD/turn{run}.mkv'
        return {t: frame[180:].astype('i2') for t, frame in
                marked_frames(movie, ffmpeg, targets, skip_seconds=145)}
    before, after = capture(5368), capture(5432)
    for tick in targets:
        diff = np.abs(before[tick]-after[tick])
        if diff.mean() >= 10 or diff.max() > 70:
            raise ValueError(f'Changed lower edge at {tick}')


def combined(root, run, bits, label, baseline):
    size = 204 if run % 4 else 208
    rows = read_tables(root, run, bits, label, 764, size, 384-size)[0]
    control = read_tables(root, baseline, bits, label, 764, size, 384-size)[0]
    previous, _ = turnover(control[2519:])
    loads, short = turnover(rows[2519:])
    saved = 4 if label in 'DZ' else int(label == 'Y' and run == 5466)
    if loads != previous-saved or (label in 'DZ' and short):
        raise ValueError(f'R{run} {label} unexpected reloads {loads} {short}')
    for a, b in zip(rows, control, strict=True):
        if any(a[k] != b[k] for k in (4, 5, 7)):
            raise ValueError(f'R{run} {label} changed route')
        if a[3] >= 2520 and a[3] % 420 == 390 and a[12].bit_count() < b[12].bit_count():
            raise ValueError(f'R{run} {label} lower stop count')
    end = 4200 if run < 5480 else 4620
    outer, inner = (34, 26) if bits < 2 else (10, 18)
    if near_gaps(rows[2520:], outer, inner, end) != near_gaps(control[2520:], outer, inner, end):
        raise ValueError(f'R{run} {label} changed nearby visibility')


def audit(root, ffmpeg=None):
    interrupted(root)
    audit_reloads(root)
    if ffmpeg:
        compare_trailing_edge(root, ffmpeg)
    for trial, previous in ((5464, 5368), (5480, 5384)):
        for index, label in enumerate('ABCDUVYZ'):
            extra = 2*(index//4)
            combined(root, trial+extra, index % 4, label, previous+extra)
    reference = {}
    for run, label, size, lamp, refused, count, picture in TRIALS:
        ready, others, seen, phases = measure(root, run, 2)
        if ready != [4204, 4206] or others or seen != 48 or phases[-1] != (
                23 if size == 208 else 20, 3+lamp, refused, 0):
            raise ValueError(f'R{run} changed crossing')
        rows = read_tables(root, run, 2, label, 764, size, 384-size)[0]
        movement = [(r[4], r[5], r[7]) for r in rows]
        if reference.setdefault(size, movement) != movement:
            raise ValueError(f'R{run} changed player route')
        expected = {10: [4200, 4201, 4202]}
        if lamp:
            expected[11] = list(range(4820, 4820+lamp))
        if near_gaps(rows[2520:], 10, 18, 4200) != expected:
            raise ValueError(f'R{run} changed draw timing')
        short = []
        if size == 204:
            short = [(16, 5256, 5260), (17, 5257, 5263)]
        elif run == 5304:
            short = [(33, 4811, 4823), (28, 4849, 4859)]
        if turnover(rows[2519:]) != (count, short):
            raise ValueError(f'R{run} changed model turnover')
        if ffmpeg:
            edge(root, run, label, ffmpeg, picture)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    audit(args.root, args.ffmpeg)
