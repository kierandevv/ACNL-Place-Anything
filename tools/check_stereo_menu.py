"""Compare normal selector playback in private EUR WA Azahar captures."""
import argparse
from pathlib import Path

from check_paired_lights import ROW, fixture, marked_frames, point, verify_recovery
from compare_stereo_pose import ITEMS


def capture(root, run, lab, model):
    seed = 5650+(run-5650) % 7
    verify_recovery(root, run, lab, root/f'mix{seed}{lab}', *fixture(root, 0, (model,)), count=1)
    base = root/f'azdense{lab}'
    rows = list(ROW.iter_unpack((base/f'user/sdmc/Vapecord/Pa{run}.bin').read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if len(rows) != 4200 or len(play) < 1700 or any(
            r[:2] != ('ABCDUVYZ'.index(lab), t) for t, r in enumerate(rows)):
        raise ValueError(f'Incomplete R{run}{lab}')
    return play, base/f'turn{run}.mkv'


def inputs(t, touch_stop=False):
    if t in (300, 1350):
        return 2
    if 430 <= t < 435:
        return 1
    if t in (580, 1600):
        return 4
    if touch_stop:
        return int(1480 <= t < 1485)
    return 2048 if t == 1480 else 0


def verify(rows, lab, touch_stop=False, legacy_x=False):
    house = lab in 'ABCD'
    actor = (272, 0, 304) if house else (1360, 112, 912)
    handle = rows[463][12]
    if not handle:
        raise ValueError('No playback')
    for t in range(250, 1700):
        r = rows[t]
        player = (actor[0]-(52 if 701 <= t <= 1300 else 0), actor[1], actor[2]+31)
        if (r[1] != rows[t-1][1]+1 or r[2:5] != (3 if house else 0, t, 0) or
                r[63] & 65535 != inputs(t, touch_stop) or r[9] != 0x8ea4a4 or r[32] != 1 or
                point(r, 33) != actor or point(r, 5) != player):
            raise ValueError(f'Position or input {t}')
        action = 15 if 303 <= t < 604 or 1353 <= t < 1624 else 6
        if 301 <= t < 303 or 1351 <= t < 1353:
            action = 98 if house else 196
        if r[63] >> 16 != action:
            raise ValueError(f'Unexpected player action {t} {r[63] >> 16}')
        stop = (touch_stop or (legacy_x and not house)) and t >= 1491
        phase = 0 if t < 446 or stop else 3 if t == 446 else 4 if t < 464 else 5
        state = 0 if t < 447 else 1 if t < 463 else 7
        if stop:
            state = 8 if t < 1497 else 0
        if (r[36] != phase or r[11] != state or (state == 7 and
                (r[12] != handle or r[13:15] != (0, 0))) or (state == 0 and r[12])):
            raise ValueError(f'Source or phase {t} {r[36]} {r[11]}')
    return rows[500][15]


def compare(room, town, legacy_x=False):
    for t in range(250, 1481 if legacy_x else 1700):
        a, b = room[t], town[t]
        if a[15] != b[15]:
            raise ValueError(f'Parameter group {t}')
        if a[15]:
            for start in (17, 25, 39, 47, 55):
                if a[start+6] != b[start+6] or any(abs(x-y) > 1e-6 for x, y in
                        zip(point(a, start+1), point(b, start+1))):
                    raise ValueError(f'Parameter mismatch {t} {start}')


def check(root, run, i):
    pair = 'ABCD'[i]+'UVYZ'[i]
    item = ITEMS[((run-5650) % 7 * 4+i) % 26]
    data = [capture(root, run, lab, item) for lab in pair]
    legacy_x = run < 5671
    for lab, (rows, _) in zip(pair, data):
        verify(rows, lab, touch_stop=run in (5671, 5685), legacy_x=legacy_x)
    compare(data[0][0], data[1][0], legacy_x=legacy_x)
    return data


WIDE = {0x2a4b, 0x2a95, 0x2c49, 0x2c4a, 0x2c4b, 0x2c4c, 0x2c4d, 0x2d61,
        0x2e18, 0x2e96, 0x30a0, 0x30c5}


def motion(movie, ffmpeg, lab, item):
    import numpy as np

    house = lab in 'ABCD'
    x = (286 if house else 263)+(24 if item in WIDE else 0)
    y = 77 if house else 102
    floor = 164 if house else 194
    frames = {}
    maximum = control = body = 0
    moving = 0
    for t, frame in marked_frames(movie, ffmpeg, range(1110, 1290), skip_seconds=88):
        if t in frames:
            raise ValueError('Duplicate marker')
        frames[t] = (frame[y-35:y, x-34:x+34].astype('i2'),
                     frame[120:180, 165:220].astype('i2'),
                     frame[floor-40:floor-3, x-19:x+19].astype('i2'))
        if t-4 not in frames:
            continue
        now = frames[t]
        prev = frames.pop(t-4)
        overhead, player, model = (np.abs(a-b) for a, b in zip(now, prev))
        maximum = max(maximum, int(overhead.max()))
        control = max(control, int(player.max()))
        body = max(body, int(model.max()))
        moving += int((model.max(axis=2) > 24).sum() >= 4)
    if len(frames) != 4 or control <= 50 or maximum > 50:
        raise ValueError(f'Review overhead {maximum}, control {control}')
    return maximum, body, moving


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    # A second route uses the on-screen Stop control in both locations.
    for i in (0, 1):
        check(args.root, 5671, i)
        # After removing the outdoor-only X shortcut, compare through close.
        check(args.root, 5692 if i else 5678, i)  # Wisp interrupted R5678 V.
        check(args.root, 5685, i+2)
    header = 'item,run,pair,parameter group'
    if args.ffmpeg:
        header += ',room overhead,town overhead,room model,town model,room movement,town movement'
    print(header)
    for j, item in enumerate(ITEMS[:26]):
        run, i = 5657+j//4, j%4
        if item in (0x2dae, 0x2e96):
            run += 7  # Wisp spoke before opening in R5661 Z or after movement in R5662 Z.
        pair = 'ABCD'[i]+'UVYZ'[i]
        data = check(args.root, run, i)
        result = [f'{item:04X}', run, pair, data[0][0][500][15]]
        if args.ffmpeg:
            measures = [motion(movie, args.ffmpeg, lab, item) for lab, (_, movie) in zip(pair, data)]
            for values in zip(*measures):
                result.extend(values)
        print(*result, sep=',', flush=True)


if __name__ == '__main__':
    main()
