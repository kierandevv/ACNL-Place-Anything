"""Check field pickup and music restoration in the two blocked-table trials."""
import argparse
from pathlib import Path

from compare_turn_pickup import read

ALL = 0xffffffff
BLOCKED = ALL & ~((1 << 2) | (1 << 3) | (1 << 8))
EMPTY = 0x7ffe


def verify(rows, standing=False, double=False):
    final = 1380 if double else 1130
    clear = 1350 if standing else final+28
    if standing and double:
        raise ValueError('Use separate trials for standing and two pickups')
    for t, row in enumerate(rows):
        if row[0] != row[6].bit_count() or row[13:15] != (0, 1):
            raise ValueError(f'Wrong actor count or song reservation at {t}')
        if row[6] & 0x108 and not row[6] & 4:
            raise ValueError(f'Child without its table at {t}')
        if row[5] != (0x2001 if 730 <= t < final+8 else EMPTY):
            raise ValueError(f'Unexpected ground item at {t}')
        if row[2] != (EMPTY if t < final+8 else 0x2001):
            raise ValueError(f'Wrong pocket 12 at {t}')
        if double and t >= 790:
            expected = (0x2002, EMPTY) if t < 1138 else (EMPTY, 0x2002)
            if row[7:9] != expected:
                raise ValueError(f'Wrong secondary item at {t}')
        if standing and 990 <= t < clear and row[7:9] != (1328, 976):
            raise ValueError('Player must stand on the blocked tile')
        if 650 <= t < 790 or (not double and 1860 <= t < 2000):
            if row[6] or row[9:12] != (0, 0, 0):
                raise ValueError(f'Active while distant at {t}')
        if 950 <= t <= clear and (row[6] != BLOCKED or row[9:12] != (0, 0, 0)):
            raise ValueError(f'Premature restoration at {t}')
        if (340 <= t < 490 or clear+45 <= t < (2000 if double else 1700)
                or t >= 2150):
            if row[6] != ALL or row[9] != 9 or not row[10] or row[11] != 7 or row[12] >= 38:
                raise ValueError(f'Table or stereo failed to resume at {t}')
    for start in ((1130, 1380) if double else (1130,)):
        if rows[start][15] != 2048 or any(r[3] != 61 for r in rows[start+1:start+28]):
            raise ValueError('Missing native field pickup')
    table = next(t for t in range(clear, clear+46) if rows[t][6] & 4)
    music = next(t for t in range(clear, clear+46) if rows[t][11] == 7)
    return table, music


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--standing', action='store_true')
    args = parser.parse_args()
    for trial, count in ((532, 2400), (533, 2000)):
        data = read(args.directory / f'Pa{trial}.bin', count)
        table, music = verify(data, args.standing and trial == 532, trial == 533)
        print(f'R{trial} table at {table}, music at {music}')
