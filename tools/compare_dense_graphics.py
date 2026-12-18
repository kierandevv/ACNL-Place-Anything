"""Audit placement, graphics limits and return counts for EUR WA stress profiles."""
import argparse
from pathlib import Path

from compare_eject import read


def audit(rows, run, target):
    fallback = run in (1268, 1269, 1277)
    admitted = (26 if target == 20 else 23) if fallback else 31 if target == 30 else 32
    fans = min(target, admitted-2)
    items = [0x2f28, 0x2a28]+[0x2c7b]*target+[0x2d42]*(30-target)
    for i, item in enumerate(items):
        trial = rows[260*i:260*(i+1)]
        if trial[0][2] != item or trial[0][0] != item or any(r[12] != 32 for r in trial):
            raise ValueError(f'Wrong test stock at {i}')
        expected = 0x7ffe if i < admitted else item
        if any(r[2] != expected for r in trial[170:]):
            raise ValueError(f'Unexpected item after Display at {i}')
    if rows[8520][3:7] != (admitted, admitted, fans, fans):
        raise ValueError('Initial active/ready/fan state')
    if run in (1268, 1269) and min(rows[8520][9:11]) >= 22420:
        raise ValueError('Expected graphics refusal')
    if run == 1273 and target == 30 and rows[8520][7] >= 96000:
        raise ValueError('Expected model refusal')
    if run in (1276, 1277):
        size = (168 if fallback else 256)*1024
        if rows[8520][9:11] != (size, size):
            raise ValueError('Wrong physical heap sizes')
    for t in (8790, 9390):
        if any(rows[t][3:7]):
            raise ValueError('Streaming did not unload')
    checkpoints = (9170, 9570, 9900, 10300, 10700)
    for i, t in enumerate(checkpoints):
        r = rows[t]
        if r[11] != max(0, i-1) or r[5] != r[6] or r[4] > admitted:
            raise ValueError(f'Unexpected visit or power state at {t}')
    return admitted, [rows[t][4] for t in checkpoints]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D trace directories')
    args = parser.parse_args()
    for run in (1268, 1269, 1272, 1273, 1276, 1277):
        for i, profile in enumerate(args.profiles):
            target = (28 if run in (1269, 1273) else 20)
            if i >= 2 and run != 1277:
                target += 2 if target == 28 else 4
            rows = read(profile/f'Pa{run}.bin', 10760)
            initial, counts = audit(rows, run, target)
            print(f'R{run} {"ABCD"[i]} requested {target} fans, admitted {initial}, returns {counts}')


if __name__ == '__main__':
    main()
