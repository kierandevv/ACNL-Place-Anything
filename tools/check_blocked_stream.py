"""Replay the same temporary snowball obstruction with the 32-slot registry full."""
from pathlib import Path
import sys

from check_mixed_tables import mask, point, read_tables


def check(root, bits):
    lab = 'ABCD'[bits]
    record = 13 if bits % 2 else 37
    blocked = 1 << record
    expected = (1296, 880 if bits % 2 else 1264)
    route = []
    for run in (2992, 2994, 3004):
        if run == 3004:
            lab = 'UVYZ'[bits]
        rows, _, _, _ = read_tables(root, run, bits, lab, 760, 240, 148, short=True)
        gaps = 0
        for r in rows[110:285]:
            if point(r, 57)[:2] != expected or mask(r, 10) & blocked:
                raise ValueError(f'{run} {lab} moved or overlapped the snowball at {r[3]}')
            z = int(point(r, 5)[2]//32)
            for k in range(48):
                if k != record and abs(z-21-2*(k//4)-(k%8 == 3)) <= 3 and not mask(r, 19) & (1 << k):
                    gaps += 1
        if point(rows[285], 57)[:2] != (1808, 1040):
            raise ValueError(f'{run} {lab} did not clear the tile')
        restore = next((r[3] for r in rows[285:] if mask(r, 19) & blocked), None)
        target = {2992: (247, 306), 2994: (0, 5), 3004: (0, 0)}[run][bits%2]
        expected_restore = 289 if run == 2994 and bits%2 else 287
        if gaps != target or restore != expected_restore:
            raise ValueError(f'{run} {lab} gaps={gaps}, restored at {restore}')
        print(run, lab, gaps, restore)
        route.append([r[5:8] for r in rows])
    if route[1:] != [route[0], route[0]]:
        raise ValueError(f'{lab} changed walking route')


if __name__ == '__main__':
    for i in range(4):
        check(Path(sys.argv[1]), i)
