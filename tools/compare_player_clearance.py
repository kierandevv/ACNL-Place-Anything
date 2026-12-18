"""Check player XZ and return timing at each edge and corner of a floor item."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_turn_pickup import read

DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, 1), (-1, -1), (1, -1))


def verify(rows, half):
    for i, (dx, dz) in enumerate(DIRECTIONS):
        start = 300+i*300
        gap = 14 if i < 4 else 10
        for t in range(60, 300):
            row = rows[start+t]
            if row[5] != i or row[2] != 0x7ffe:
                raise ValueError(f'Unexpected sequence or pocket at {start+t}')
            # Position injected on 210. The next sample sees the actor.
            expected = int(t >= 211)
            if row[0] != expected or row[6] != expected << 2:
                raise ValueError(f'Unexpected restoration at {start+t}')
            if t < 100:
                continue
            offset = half+gap+int(t >= 210)
            target = (1280+half+dx*offset, 928+half+dz*offset)
            if (value(row[7]), value(row[8])) != target:
                raise ValueError(f'Player displaced at {start+t}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    parser.add_argument('tv', type=Path)
    args = parser.parse_args()
    verify(read(args.table, 2700), 32)
    verify(read(args.tv, 2700), 16)
    print('16 clearances verified, no player displacement')
