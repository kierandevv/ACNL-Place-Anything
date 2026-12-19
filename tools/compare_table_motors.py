"""Compare tabletop power, audio and pickup in private EUR WA Azahar trials."""
import sys
from pathlib import Path

import numpy as np

from compare_pcm import RATE, correlation, isolated_ranges, read as pcm
from compare_support_turns import HEIGHT, SUPPORTS, SPAN
from compare_turn_pickup import read

PAIRS = ('AC', 'BD', 'UY', 'VZ')
MIXER, TOY, CLOCK = 0x2c2a, 0x2b3c, 0x309c


def capture(root, run, lab, size):
    folder = root/f'voice2460{lab}/user/sdmc/Vapecord'
    a, hands = (np.array(read(folder/f'{prefix}{run}.bin', size), dtype='<u4')
                for prefix in ('Pa', 'Arms'))
    pos = np.fromfile(folder/f'Pos{run}.bin', '<u4').reshape(size, 24)
    if (not np.array_equal(a[:, :2], hands[:, :2]) or
            not np.array_equal(a[:, 1], np.arange(size)) or
            not np.array_equal(a[:, [15, 4]], hands[:, 3:5])):
        raise ValueError('Mismatched trace')
    return a, hands, pos, pcm(root/f'voice{run}{lab}.pcm')


def cue(pos, sound, start, stop, *, base=False, interval=None):
    at = 0 if base else 12
    active = (pos[:, [at+3, at+4, at+7]] == sound).any(axis=1)
    observed = np.flatnonzero(active)
    if interval:
        observed = np.flatnonzero(active & ~np.r_[False, active[:-1]])
    if not np.array_equal(observed, np.arange(start, stop, interval or 1)):
        raise ValueError(f'Unexpected timing for {sound:08X}')


def pickup(a, hands, pos, child, support, upper, lower, pocket):
    for t, item, slot, phase, clip in ((upper, child, 8, 13, 166),
                                       (lower, support, pocket, 6, 37)):
        cue(pos, 0x1000951, t, t+7, base=phase == 6)
        if (hands[t, slot] != item or hands[t-1, slot] != 0x7ffe or
                a[t+2, 4] != clip or not np.all(a[t:t+7, phase] == 6)):
            raise ValueError('Incorrect transfer, clip or shrink')
    if a[upper+10, 9] or not a[upper+10, 7] or a[-1, 7]:
        raise ValueError('Pickup order')


def fireplace(root):
    for pair, item in zip(PAIRS[:2], (MIXER, CLOCK)):
        waves = []
        for lab in pair:
            a, hands, pos, audio = capture(root, 2493, lab, 1600)
            cue(pos, 0x10007e8, 184, 1421, base=True)
            if item == MIXER:
                cue(pos, 0x1000826, 711, 1264)
            else:
                cue(pos, 0x1000120, 725, 1264, interval=15)
            pickup(a, hands, pos, item, 0x2c44, 1264, 1421, 9)
            waves.append(audio[isolated_ranges(audio, 1)[0]])
        x, y = waves
        if (len(x) != len(y) or len(x) < 42*RATE or
                not np.array_equal(x[34*RATE:41*RATE], y[34*RATE:41*RATE]) or
                min(correlation(x.astype(float), y.astype(float))) < .999):
            raise ValueError('Fireplace changed during upper pickup')


def heights(root, item, run, column, lab):
    a, hands, pos, audio = capture(root, run, lab, SPAN*5)
    storage = column == 2 and item != TOY
    count = (4 if storage else 5) * (11 if item == CLOCK else 1)
    plays = iter(isolated_ranges(audio, count))
    for i, support in enumerate(SUPPORTS[column::4]):
        s = slice(i*SPAN, (i+1)*SPAN)
        p, r, h = a[s], hands[s], pos[s]
        xyz = h.view('<f4')
        if (not np.all(p[:, 0] == support) or not p[530, 7] or not p[530, 9]
                or p[530, 14] >= 48 or xyz[530, 13]-xyz[530, 1] != HEIGHT[support]):
            raise ValueError(f'Wrong attachment on {support:04X}')
        pickup(p, r, h, item, support, 714, 841, 9)
        if storage and support == 0x2ba0:
            if p[590, 4] != 180 or np.isin(h[:, [15, 16, 19]], [0x1000826, 0x1000120]).any():
                raise ValueError('Storage lost priority')
            continue
        if item == MIXER:
            cue(h, 0x1000826, 546, 714)
        elif item == TOY:
            cue(h, 0x1000824, 444, 714)
        else:
            cue(h, 0x1000120, 560, 714, interval=15)
        yield support, [audio[next(plays)] for _ in range(11 if item == CLOCK else 1)]


def measure(root, item):
    for column, pair in enumerate(PAIRS):
        run = {MIXER: 2497 if column == 2 else 2494, CLOCK: 2495, TOY: 2496}[item]
        for (support, room), (other, town) in zip(
                *(heights(root, item, run, column, lab) for lab in pair), strict=True):
            if support != other:
                raise ValueError('Support mismatch')
            for x, y in zip(room, town, strict=True):
                limit = min(len(x), len(y)) - (0 if item == CLOCK else RATE)
                if item == TOY and (limit < 5*RATE or
                                    np.max(np.abs(x[2*RATE:5*RATE].astype(int)-y[2*RATE:5*RATE])) > 1):
                    raise ValueError('Unexpected steady motor level')
                a, b = x[:limit].astype(float), y[:limit].astype(float)
                yield (support, len(x), len(y), min(correlation(a, b)),
                       np.linalg.norm(b)/np.linalg.norm(a), np.max(np.abs(a-b)))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    fireplace(root)
    for item, count in ((MIXER, 19), (CLOCK, 209), (TOY, 20)):
        rows = list(measure(root, item))
        if len(rows) != count:
            raise ValueError('Missing recording')
        for support, left, right, score, gain, peak in rows:
            if (not score >= .999 or not .995 <= gain <= 1.005 or
                    abs(left-right) > RATE*.025 or
                    (item == CLOCK and (peak or left != 1889 or right != 1889))):
                raise ValueError(f'Unexpected audio on {support:04X} with {item:04X}')
        print(f'{item:04X}', count, 'exact windows', sum(r[-1] == 0 for r in rows),
              'minimum correlation', min(r[3] for r in rows),
              'maximum duration difference', max(abs(r[1]-r[2]) for r in rows))
