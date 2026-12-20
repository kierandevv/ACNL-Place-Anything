"""Validate light process recovery with controlled creation failures in Azahar."""
import argparse
from pathlib import Path

from check_separate_lights import (
    ROW, TWINS, check_pair, check_source, marked_frames, separated, verify_recovery,
)


def check_visit(samples, visit, mode, bits):
    start = visit << 16
    block = set()
    for t in range(start+160, start+230):
        row, prev = samples[t], samples[t-1]
        check_pair(row, bits, 944)
        if (row[30:32] != (6, 12) or row[0] != bits+4 or row[4] != mode or (row[27], row[63]) != TWINS
                or not row[8] or row[50] <= 0x20000):
            raise ValueError(f'Wrong scene, failure mode or furniture at {t}')
        if row[19] != prev[19]+1 or row[28] != prev[28]+int(mode == 3):
            raise ValueError(f'Wrong process count at {t}')
        if mode == 3:
            if not row[17] or row[17] == row[18] or row[8] != row[18]:
                raise ValueError(f'Invalid light pair at {t}')
            check_source(row, False, bits & 1, 1264, 0, 944, (0, .32, 0))
            check_source(row, True, bits & 2, 1392, 0, 944, (.32, 0, .32))
        else:
            if row[17] or row[18]:
                raise ValueError(f'Stale process at {t}')
            magenta = .32 if bits & 2 else 0
            tint = (magenta, .32 if bits & 1 else 0, magenta)
            check_source(row, False, bits, 1392 if bits == 2 else 1264, 0, 944, tint)
        block.add(row[29])
    if len(block) != 1 or not all(block):
        raise ValueError(f'Unstable stage block in visit {visit}')
    return block.pop()


def check(root, run, bits, ffmpeg):
    import numpy as np

    lab, seed = 'ABCD'[bits], 'UVYZ'[bits]
    base = root/f'azdense{lab}'
    verify_recovery(root, run, lab, root/f'twin2834{seed}', *separated(root, bits, True), count=2)
    trace = base/f'user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(trace.read_bytes()))
    samples = {r[3]: r for r in rows if r[3] != 0xffffffff}
    inside = [r for r in rows if r[2] == 3 and r[29] == 130]
    if len(inside) != 3 or any(r[8] for r in inside):
        raise ValueError(f'{trace} expected three house entries with no point instance')
    for r in inside:
        window = rows[r[1]-120:r[1]+16]
        if len(window) != 136 or any(q[2] != 3 or q[8] or q[19] != r[19] or q[28] != r[28]
                                     for q in window):
            raise ValueError(f'{trace} point updates inside')
    modes = (3, 3, 3, 3) if run == 2835 else (3, 1, 2, 3)
    blocks = [check_visit(samples, i, mode, bits) for i, mode in enumerate(modes)]
    if blocks[1] != blocks[2] or (run == 2835 and blocks[2] != blocks[3]):
        raise ValueError('Stage block shrank on repeated return')
    print(run, lab, 'stage blocks', blocks)
    ticks = [1024*i+t for i in range(4) for t in range(200, 230, 3)]
    values = [[] for _ in modes]
    for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, ticks):
        values[t//1024].append([frame[208:226, x:x+34].mean(axis=(0, 1)) for x in (110, 267)])
    return np.mean(values, axis=1)


def main():
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for run in (2835, 2838, 2840):
        values = np.array([check(args.root, run, bits, args.ffmpeg) for bits in range(4)])
        delta = values-values[0]
        print(run, 'both on, ground RGB changes per visit', delta[3].round(2))
        for i in range(4):
            left, right = delta[3, i]
            if run != 2835 and i in (1, 2):
                if min(left) < 10 or max(abs(right)) > 2:
                    raise ValueError('Single-point fallback did not combine colours')
            elif (left[1] < 10 or min(right[0], right[2]) < 10
                  or np.max(abs(delta[3, i]-delta[1, i]-delta[2, i])) > 2):
                raise ValueError('Separate light pools did not return')


if __name__ == '__main__':
    main()
