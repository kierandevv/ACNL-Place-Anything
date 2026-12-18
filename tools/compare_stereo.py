"""Compare EUR WA stereo distance, gain and balance in paired room and town traces."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_turn_pickup import read


def playback(rows, town, pair):
    handle, obj = rows[600][7:9]
    first, last = rows[600][6], rows[1200][6]
    if not handle or not obj or first >= 48 or last >= 48 or (first != last) != pair:
        raise ValueError('Missing stereo or wrong source change')
    for t in range(596, 1740):
        r = rows[t]
        if (r[5] != 7 or r[7:9] != (handle, obj) or r[6] != (first if t < 1180 else last)
                or r[2] != int(not town)):
            raise ValueError(f'Playback, fade flag or source mismatch at {t}')
    if town and (rows[579][2] != 1 or rows[1740][2] != 1 or rows[1740][7]
                 or any(rows[1741][7:9])):
        raise ValueError('Stop failed to release playback and restore the camera fade')


def compare(house, town, pair, moving):
    playback(house, False, pair)
    playback(town, True, pair)
    if moving:
        for rows in (house, town):
            for start in (640, 1250):
                positions = [value(r[3]) for r in rows[start:start+180]]
                if max(positions)-min(positions) < 55:
                    raise ValueError(f'Incomplete walk at {start}')
    peaks = [0.0]*7
    samples = 0
    for t in range(596, 1740):
        # Synthetic jumps bypass normal movement. The camera sees a warp
        # one update later. Compare ordinary movement without a time shift.
        if moving:
            if t in (1080, 1081):
                continue
        elif 600 <= t < 1720 and (t-600) % 80 < 2:
            continue
        a, b = house[t], town[t]
        if (abs(value(b[3])-value(a[3])-1056) > .03
                or abs(value(b[4])-value(a[4])-640) > .01):
            raise ValueError(f'Different player positions at {t}')
        for row, centre, prev in ((a, 240, house), (b, 1296, town)):
            source = centre + (64 if pair and t >= 1181 else 0)
            if moving:
                if abs(value(row[9])+value(prev[t-1][3])-source) > .001:
                    raise ValueError(f'Listener timing mismatch at {t}')
            elif abs(value(row[9])+value(row[3])-source) > .001:
                raise ValueError(f'Stereo source mismatch at {t}')
        for j in range(9, 16):
            peaks[j-9] = max(peaks[j-9], abs(value(a[j])-value(b[j])))
        samples += 1
    limits = (.03, .01, .0001, .0001, .0001, .0001, .0001) if moving else (
        .0001, .00005, .00001, .00001, .00001, .00001, .00001)
    if any(x > limit for x, limit in zip(peaks, limits)):
        raise ValueError(f'Peak mixer differences {peaks}')
    return samples, peaks


def transfer(rows, child):
    after = 0xfffffeff if child else 0xfffffef3
    for t, row in enumerate(rows):
        if row[7] != int(not row[8]):
            raise ValueError(f'Stereo fade left in the wrong state at {t}')
        if row[13:15] != ((0, 1) if t < 837 else (1, 0)):
            raise ValueError(f'Song ownership changed at {t}')
        if 1190 <= t < 1300 and (row[6] or row[8] or row[10]):
            raise ValueError('Distant stereo still active')
        if 340 <= t < 1060 or t >= 1440:
            if (row[6] != (0xffffffff if t < 837 else after) or row[9] != (9 if t < 837 else 5)
                    or not row[10] or row[11] != 7 or (t < 1060 and row[10] != rows[340][10])):
                raise ValueError(f'Stereo interrupted during withdrawal at {t}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('single', 'pair'):
        parser.add_argument(name, type=Path, nargs=2, help='House and town trace directories')
    parser.add_argument('withdrawal', nargs=2, type=Path, help='R566 table and child files')
    args = parser.parse_args()
    for two, (house, town) in enumerate((args.single, args.pair)):
        for trial in (564, 568):
            path = f'Pa{trial}.bin'
            count, peaks = compare(read(house / path, 1800), read(town / path, 1800),
                                   two, trial == 568)
            print(f'R{trial}, {two+1} sources, {count} samples, peak errors', *peaks)
        transfer(read(args.withdrawal[two], 1600), two)
