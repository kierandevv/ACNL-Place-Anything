"""Inspect the space above four music players in private EUR WA captures."""
import argparse
from pathlib import Path

from check_paired_lights import ROW, fixture, marked_frames, point, verify_recovery


def trace(root, lab, item, ramp):
    run = 5640 if lab in 'AU' else 5641
    house = lab in 'ABCD'
    verify_recovery(root, run, lab, root/f'mix5640{lab}', *fixture(root, 0, (item,)), count=1)
    base = root/f'azdense{lab}'
    rows = list(ROW.iter_unpack((base/f'user/sdmc/Vapecord/Pa{run}.bin').read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if len(rows) != 7000 or len(play) < 2270 or any(
            r[:2] != ('ABCDUVYZ'.index(lab), t) for t, r in enumerate(rows)):
        raise ValueError(f'Incomplete trace {lab}')
    actor = (272, 0, 304) if house else (1360, 112, 912)
    start = 417 if house else 416
    for t in range(260, 2270):
        r = play[t]
        if (r[1] != play[t-1][1]+1 or r[2:5] != (3 if house else 0, t, 0)
                or point(r, 33) != actor or r[32] != 1 or r[9] != 0x8ea4a4
                or point(r, 5) != (actor[0]-52, actor[1], actor[2]+31)):
            raise ValueError(f'Stereo or listener moved {lab} {t}')
        phase = 4 if 401 <= t <= start else 5 if start < t <= 2000 else 0
        active = start <= t <= 2000
        if r[36] != phase or (active and (r[11] != 7 or not r[12] or r[13:15] != (0, 0))):
            raise ValueError(f'Playback mismatch {lab} {t}')
        if t >= 2007 and (r[11] or r[12]):
            raise ValueError(f'Stereo did not stop {lab} {t}')
        # These are actor parameters, not a count of visible particles.
        if r[15] != int(ramp):
            raise ValueError(f'Unexpected parameter group {lab}')
        if ramp:
            target = start+2 <= t <= 2000
            value = max(0, min(5, t-start-1, 2005-t))/5
            if r[23] != target or any(abs(x-y) > 1e-6 for x, y in
                                      zip(point(r, 18), (target, value, value))):
                raise ValueError(f'Unexpected ramp {lab} {t}')
    return base/f'turn{run}.mkv'


def motion(movie, ffmpeg, lab):
    import numpy as np

    house = lab in 'ABCD'
    x = (286 if house else 263) + (24 if lab in 'CY' else 0)
    # Stay above the back wall seam indoors to exclude roaming insects.
    y = 87 if house else 129
    frames = {}
    maximum = control = 0
    for t, frame in marked_frames(movie, ffmpeg, range(260, 2270)):
        frames[t] = (frame[y-35:y, x-34:x+34].astype(int),
                     frame[120:180, 165:220].astype(int))
    for t in range(260, 2266):
        here, player = frames[t]
        later, moved = frames[t+4]
        maximum = max(maximum, int(np.abs(here-later).max()))
        control = max(control, int(np.abs(player-moved).max()))
    if control <= 50 or maximum > 50:
        raise ValueError(f'Review {lab} motion, overhead {maximum}, player {control}')
    return maximum, control


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for item, pair, ramp in ((0x2a5e, 'AU', True), (0x2c46, 'BV', False),
                             (0x2a95, 'CY', True), (0x2cfe, 'DZ', False)):
        for lab in pair:
            movie = trace(args.root, lab, item, ramp)
            print(f'{item:04X}', lab, motion(movie, args.ffmpeg, lab) if args.ffmpeg else 'trace')


if __name__ == '__main__':
    main()
