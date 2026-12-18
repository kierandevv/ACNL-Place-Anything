"""Validate EKG handoffs under native channel pressure in isolated EUR WA profiles."""
import argparse
from pathlib import Path

from compare_eject import read
from compare_pcm import read as pcm
from compare_switch_audio import clip, match

FAN, CRICKET, EKG = 0x100082a, 0x10007ae, 0x10009bd


def control(rows, fans):
    for t in range(3800, 4600):
        r = rows[t]
        on = 3846 <= t < 4416 and (t-3846) % 380 < 190
        granted = 3847 <= t < 4417 and (t-3847) % 380 < 190
        audible = 3849 <= t < 4417 and (t-3849) % 380 < 188
        if (r[2] != 0x7ffe or r[3] != fans+granted or r[6:8] != (8, 60)
                or r[9:12] != (3, granted, on) or r[13] != (EKG if audible else 0)):
            raise ValueError(f'Fan control changed at {t}')


def pressure(rows):
    delays = []
    for i in range(4):
        start = 746+840*i
        stop = start+420
        onset = next((t for t in range(start, stop) if EKG in rows[t][12:14]), None)
        if onset is None or onset-start not in ((3, 4) if i == 0 else (3,)):
            raise ValueError(f'Missed or late EKG at {start}')
        delays.append(onset-start)
        for t in range(start-12, stop+40):
            r = rows[t]
            voices = r[2:5]
            active = onset <= t <= stop
            grant = start < t <= stop
            # The diagnostic samples the list before holding the cricket
            # and reads the count afterwards. Account for its first grant.
            joined = bool(r[14]) and not rows[t-1][14] and CRICKET not in voices
            if (r[0] != 0x2ff5 or r[6:8] != (3, 3) or r[9:12] != (3, grant, start <= t < stop)
                    or r[15] != 8+grant or sum(bool(h) for h in voices)+joined != r[8] or r[8] > 3):
                raise ValueError(f'Unexpected power, grant or player capacity at {t}')
            if (EKG in r[12:14]) != active or (EKG in voices) != active or FAN not in voices:
                raise ValueError(f'Lost fan or incorrect loop playback at {t}')
            if t >= 750 and (CRICKET in voices) != (i < 2):
                raise ValueError(f'Incorrect insect playback at {t}')
            if onset <= t < stop and r[8] != 3:
                raise ValueError(f'Incomplete mix at {t}')
    return delays


def seasonal(rows, month, interrupted=False):
    date = rows[0][5]
    if (date >> 16 & 255) != month or (date & 65535) != 2027 or date >> 24 != 17:
        raise ValueError('Unexpected game date')
    baseline = rows[730][15]
    if baseline not in (7, 8):
        raise ValueError('Unexpected fan request count')
    ambient = set()
    maximum = 0
    # R1347 W entered another action on the last requested stop.
    # Score all four starts, and check that the device stayed on.
    if interrupted:
        if (rows[3681][14] != 106 or rows[3684][14] != 107
                or any(not r[11] or EKG not in r[12:14] for r in rows[3686:])):
            raise ValueError('Unexpected final interaction')
    for t in range(730, 3686 if interrupted else 4200):
        row = rows[t]
        voices = [v for v in row[2:5] if v]
        power = 746 <= t < 4106 and (t-746) % 840 < 420
        grant = 747 <= t < 4106 and (t-747) % 840 < 420
        playing = 749 <= t < 4106 and (t-749) % 840 <= 417
        if (row[0] != 0x2ff5 or row[5] != date or row[6:8] != (3, 3)
                or row[8] != len(voices) or row[9:12] != (3, grant, power)
                or row[15] != baseline+grant or FAN not in voices
                or (EKG in row[12:14]) != playing or (EKG in voices) != playing):
            raise ValueError(f'Seasonal audio mismatch at {t}')
        other = [v for v in voices if v not in (FAN, EKG)]
        ambient.update(other)
        maximum = max(maximum, len(other))
    print(f'Month {month} baseline {baseline}, other voices {sorted(map(hex, ambient))}, peak {maximum}')


def recording(room, town):
    scores = []
    for i in range(4):
        for t, anchor in ((646, 91.45), (683, 91.55)):
            ref = clip(room, 0, t, anchor, 2500)
            at = 62.7 + .03343*(t+100+840*i)
            good, _ = match(ref, town, at, 1.2, 2)
            quiet, _ = match(ref, town, at-8, 1.2, 2)
            if not (good >= .4 and good-quiet >= .3):
                raise ValueError(f'Inconclusive EKG excerpt for start {i+1}, tick {t}')
            scores.append((good, quiet))
    return min(a for a, _ in scores), max(b for _, b in scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('profiles', nargs=6, type=Path, help='A B C D W X trace directories')
    parser.add_argument('--control', type=int, default=1074)
    parser.add_argument('--run', type=int, default=1073)
    parser.add_argument('--seasons', action='store_true', help='Include natural sound runs R1344–48')
    args = parser.parse_args()
    for n, folder in zip('ABCD', args.profiles):
        control(read(folder/f'Pa{args.control}.bin', 4600), 3 if n in 'AC' else 4)
    print('Indoor and outdoor EKG controls passed with three and four fans')
    room = pcm(args.audio/'a1046A.pcm')
    for n, folder in zip('WX', args.profiles[4:]):
        if args.seasons:
            for run, month in enumerate((1, 4, 7, 10, 10), 1344):
                seasonal(read(folder/f'Pa{run}.bin', 4200), month, run == 1347 and n == 'W')
        delays = pressure(read(folder/f'Pa{args.run}.bin', 4200))
        low, high = recording(room, pcm(args.audio/f'a{args.run}{n}.pcm'))
        print(f'{n} delays {delays}, minimum match {low:.3f}, maximum control {high:.3f}')


if __name__ == '__main__':
    main()
