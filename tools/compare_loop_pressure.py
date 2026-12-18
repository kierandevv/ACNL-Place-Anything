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
    args = parser.parse_args()
    for n, folder in zip('ABCD', args.profiles):
        control(read(folder/f'Pa{args.control}.bin', 4600), 3 if n in 'AC' else 4)
    print('Indoor and outdoor EKG controls passed with three and four fans')
    room = pcm(args.audio/'a1046A.pcm')
    for n, folder in zip('WX', args.profiles[4:]):
        delays = pressure(read(folder/f'Pa{args.run}.bin', 4200))
        low, high = recording(room, pcm(args.audio/f'a{args.run}{n}.pcm'))
        print(f'{n} delays {delays}, minimum match {low:.3f}, maximum control {high:.3f}')


if __name__ == '__main__':
    main()
