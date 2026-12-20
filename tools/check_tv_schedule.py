"""Check native TV programme changes in the saved EUR WA desktop TV fixture."""
import argparse
from itertools import groupby
from pathlib import Path

from check_saved_tv import audio, capture, compare, point


def sequence(rows, expected, screen, channel, end):
    segments = [(p, list(g)) for p, g in groupby(rows[200:end], lambda r: r[11] >> 8)]
    if tuple(p for p, _ in segments) != expected:
        raise ValueError('Unexpected schedule')
    previous = None
    for programme, group in segments:
        if previous and (group[0][10] or previous[12] == group[0][12]):
            raise ValueError('Missing frame reset or audio handoff')
        mute = (3 if programme == 21 else 1) if previous else 0
        for i, r in enumerate(group):
            if r[11] & 255 != channel or r[12] != group[0][12]:
                raise ValueError('Source changed within a programme')
            if i and r[10] != group[i-1][10]+1:
                # The outgoing animation can also reset while its replacement loads.
                if r[10] or (i != len(group)-1 and
                             group[i-1][10] != {6: 780, 21: 450, 19: 900, 2: 600, 255: 600}.get(programme)):
                    raise ValueError(f'Unexpected frame discontinuity {programme} {i}')
            scale, distance, volume = point(r, 19)
            if (abs(scale-.45) > 1e-6 or not .85 < distance <= 1 or
                    abs(volume - (0 if i < mute else .45*distance)) > 1e-6):
                raise ValueError(f'Incorrect programme gain {programme} {i}')
            if screen:
                # Weather is schedule ID 255, but follows the 22 regular sound groups.
                bank = 22 if programme == 255 else programme
                if tuple(r[38:40]) != (0x6000012+bank, channel) or not r[42]:
                    raise ValueError('Missing screen or wrong programme sound group')
                if i and r[40] >> 8 != group[i-1][40] & 255:
                    raise ValueError(f'Late texture copy {programme} {i}')
                if not i and previous and r[42] != previous[42]:
                    raise ValueError('Unexpected texture before first copy')
        previous = group[-1]
    return segments


def check_pair(room, town, expected, screen, *, channel=12, end=5100):
    counts = {}
    for (programme, a), (_, u) in zip(sequence(room, expected, screen, channel, end),
                                     sequence(town, expected, screen, channel, end)):
        if programme == expected[0]:
            # Initial playback began at different times. Align by native frame.
            start = max(a[0][10], u[0][10])
            a, u = a[start-a[0][10]:], u[start-u[0][10]:]
        if min(len(a), len(u)) < 600:
            raise ValueError("Short aligned programme")
        count = 0
        for x, y in zip(a, u):
            # Preloading may begin on different frames. Keep comparing the
            # displayed programme until its animation resets for the swap.
            if x[10] != y[10]:
                if programme != expected[-1] and not min(x[10], y[10]):
                    break
                raise ValueError(f'Frame mismatch {programme} {count}')
            # A silent source can retain old distance and pan until its first cue.
            if (x[16:20] != y[16:20] or x[21] != y[21] or
                    (x[21] and x[20:26] != y[20:26])):
                raise ValueError(f'Audio mismatch {programme} {count}')
            if screen and count and (x[40], x[42]) != (y[40], y[42]):
                raise ValueError(f'Picture mismatch {programme} {count}')
            count += 1
        if count < min(len(a), len(u))-1:
            raise ValueError(f'Lost frame alignment {programme} {count}')
        counts[programme] = count
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for run, side, expected in [
            (5603, 0, (6, 21, 19)), (5605, 40, (14, 19, 2)), (5606, 40, (2, 255))]:
        room, town, _, _ = [capture(args.root, run, n, side) for n in 'AUBV']
        print(run, check_pair(room, town, expected, bool(side)))
        if args.ffmpeg:
            a, u, b, v = [audio(args.root, run, n, args.ffmpeg) for n in 'AUBV']
            windows = (range(155, 242),) if run == 5606 else (range(155, 196), range(215, 242))
            for programme, window in zip(expected[1:], windows, strict=True):
                starts = [next(r[1] for r in rows if r[11] >> 8 == programme)
                          for rows in (room, town)]
                lead = (starts[0]-starts[1])/30
                counts = [len(compare(x, y, window, lead, 1)) for x, y in ((a, u), (a, v), (b, u))]
                print(run, window, counts)
                if counts[0] < max(counts[1:])+3:
                    raise ValueError('Inconclusive sound comparison')


if __name__ == '__main__':
    main()
