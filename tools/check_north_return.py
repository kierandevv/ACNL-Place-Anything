"""Compare northbound turnover with the marked EUR Welcome amiibo captures."""
import argparse
from itertools import groupby
from pathlib import Path

from check_dual_tables import ROW, mask, measure, near_gaps, read_tables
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


def audit(root, ffmpeg=None):
    interrupted(root)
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
