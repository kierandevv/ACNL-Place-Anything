"""Measure moved effects in isolated EUR WA day and night captures."""
import argparse
from pathlib import Path

import numpy as np

from compare_drag import value
from compare_eject import read
from compare_pcm import RATE, read as pcm
from compare_receiver_audio import match

# Crops around the translated effect, in the original 400 x 240 top screen.
BOXES = {
    'U': ((98, 105, 107, 114), (144, 36, 170, 63)),
    'Y': ((124, 62, 133, 71), (178, 2, 199, 21)),
    'V': ((66, 86, 97, 104), (97, 102, 101, 118)),
    'Z': ((87, 49, 119, 65), (125, 47, 130, 70)),
}


def brightness(movie, stamp, box):
    x, y, right, bottom = box
    movie.seek(int(stamp*1000000))
    samples = []
    for frame in movie.decode(video=0):
        if frame.time >= stamp:
            if frame.width != 400 or frame.height != 480:
                raise ValueError('Unexpected Azahar capture size')
            samples.append(frame.to_ndarray(format='gray')[y:bottom, x:right].astype(float))
            if len(samples) == 18:
                return float(np.mean(samples))
    raise ValueError('Short capture')


def check_effect(room, town, item):
    delta = 640
    loop = {0x2b35: 0x100086c, 0x2e77: 0x1000936, 0x2fce: 0x10009b9}.get(item)
    for t in range(260, 1670):
        a, b = room[t], town[t]
        power = int((item != 0x2fce or t >= 286) and not 1016 <= t < 1346)
        if (a[4] != b[4] or a[10] != b[10] or a[12] != b[12] or a[15] != b[15]
                or abs(value(b[6])-value(a[6])-delta) > .001):
            raise ValueError(f'{item:04X} motion or power target mismatch at {t}')
        for r, z in ((a, 336), (b, 976)):
            if r[0] != item or r[2] != 0x7ffe or not r[9] or r[5] != power or r[13]:
                raise ValueError(f'{item:04X} actor, power or point light at {t}')
            if (t < 640 and value(r[6]) != z) or (t >= 730 and value(r[6]) != z-32):
                raise ValueError(f'{item:04X} wrong displacement at {t}')
            playing = (item != 0x2fce or t >= 287) and not 1017 <= t < 1347
            if loop and (loop in r[7:9]) != playing:
                raise ValueError(f'{item:04X} loop at {t}')
    for rows in (room, town):
        if rows[1671][2] != item or rows[-1][9] or rows[-1][2] != item:
            raise ValueError('Pickup failed')


def audio_score(template, town, at, control):
    good, _ = match(template, town, at, .45, 2)
    quiet, _ = match(template, town, control, .45, 2)
    if not (good > .1 and good-quiet > .08):
        raise ValueError(f'Effect inconclusive at {at:.2f} seconds')
    return good, quiet


def recordings(folder, run, n, m):
    import av

    for key in (n, m):
        with av.open(str(folder/f'out{run}{key}.mkv')) as movie:
            for index, box in enumerate(BOXES[key]):
                start = 91.4 if key == n else 62.7
                levels = [brightness(movie, start+(1800*index+t)*.03343, box)
                          for t in (880, 1200, 1520)]
                if not min(levels[0], levels[2]) > levels[1]+2:
                    raise ValueError(f'No visible change for {key} region {index}')
                print(f'{run} {key} {index}', [round(x, 1) for x in levels])
    room = pcm(folder/f'a{run}{n}.pcm')
    town = pcm(folder/f'a{run}{m}.pcm')
    scores = []
    for index in ((1,) if n == 'U' else (0, 1)):
        for t in (337, 852, 1445):
            offset = .03343*(index*1800+t)
            begin = round((91.4+offset)*RATE)
            control = 62.7+.03343*(index*1800+1200)
            scores.append(audio_score(room[begin:begin+16000], town, 62.7+offset, control))
    if n == 'U':
        # Use the same daytime indoor clicks for both times of day.
        baseline = pcm(folder/'a1108U.pcm')
        for t in (1016, 1346):
            begin = round((91.4+t*.03343)*RATE)
            scores.append(audio_score(baseline[begin:begin+2500], town,
                                      62.7+t*.03343, 62.7+1200*.03343))
    print(f'{len(scores)} sound matches, minimum {min(x for x, _ in scores):.3f}, '
          f'maximum off control {max(y for _, y in scores):.3f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Private PCM and MKV captures')
    parser.add_argument('profiles', nargs=4, type=Path, help='U V Y Z trace folders')
    args = parser.parse_args()
    profiles = dict(zip('UVYZ', args.profiles))
    for run in (1108, 1109):
        for (n, m), ids in (('UY', (0x2d02, 0x2e77)), ('VZ', (0x2b35, 0x2fce))):
            captures = [read(profiles[k]/f'Pa{run}.bin', 3600) for k in (n, m)]
            for j, item in enumerate(ids):
                room, town = [rows[j*1800:j*1800+1800] for rows in captures]
                check_effect(room, town, item)
            recordings(args.folder, run, n, m)


if __name__ == '__main__':
    main()
