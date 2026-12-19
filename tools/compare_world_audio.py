"""Verify actor audio binding, walking and instrument voice traces."""
import argparse
import math
from pathlib import Path
from struct import Struct

from compare_eject import read

WORD = Struct('<I')
FLOAT = Struct('<f')


def value(word):
    x, = FLOAT.unpack(WORD.pack(word))
    if not math.isfinite(x):
        raise ValueError('Non-finite mixer value')
    return x


def dense(rows):
    for r in rows:
        count, tick, audio, faded, ready, other, drawn, shared = r[:8]
        if (count > 32 or count != r[10].bit_count() or audio > count or other
                or shared or faded or ready > count or drawn > count):
            raise ValueError(f'Invalid audio binding at {tick}')
        if (350 <= tick < 800 or tick >= 1500) and min(count, audio, ready, drawn) != 32:
            raise ValueError(f'Incomplete cluster at {tick}')
        if 1050 <= tick < 1100 and count:
            raise ValueError(f'Failed to stream out at {tick}')


def walk(rows, origin):
    positions = []
    for t in range(1040, 1280):
        r = rows[t]
        x = value(r[3]) - origin
        positions.append(x)
        if (r[0] != 0x2c3f or r[2] != 0x7ffe or r[6] != 0x1000829 or r[13] != 2
                or abs(value(rows[t+1][8]) + x) > .001):
            raise ValueError(f'Missing motor or misplaced listener at {t}')
    if min(positions) > -35 or max(positions) < 35:
        raise ValueError('Missing left or right approach')
    if rows[1641][2] != 0x2c3f:
        raise ValueError('Failed motor pickup')


def compare_walk(room, town):
    walk(room, 240)
    walk(town, 1296)
    for field, tolerance in ((8, .02), (9, .005), (10, .0001), (15, .0001)):
        peak = max(abs(value(a[field])-value(b[field]))
                   for a, b in zip(room[1040:1280], town[1040:1280]))
        if peak > tolerance:
            raise ValueError(f'Walking field {field} error {peak}')


def notes(rows, item):
    starts = [t for t in range(640, 1640) if rows[t][6] and not rows[t-1][6]]
    if starts != list(range(641, 1600, 120)):
        raise ValueError(f'Wrong instrument attacks {starts}')
    if rows[1641][2] != item or any(r[0] != item or r[2] != 0x7ffe or r[13] != 2
                                    for r in rows[640:1640]):
        raise ValueError('Missing instrument or pickup')
    if any(rows[t+119][6] for t in starts):
        raise ValueError("Sustained voice across taps")
    return [next(i for i in range(1, 120) if not rows[t+i][6]) for t in starts]


def attacks(room, town, item, pickup, first=640):
    expected = list(range(first+1, pickup-50, 60))
    for rows in (room, town):
        if rows[pickup+1][2] != item:
            raise ValueError(f'{item:04X} missing pickup')
        starts = [t for t in range(first, pickup) if rows[t][6] and not rows[t-1][6]]
        if starts != expected or any(rows[t][10] for t in starts):
            raise ValueError(f'{item:04X} missing or late instrument attack')
        for t in range(first, pickup):
            r = rows[t]
            held = int((t-first) % 60 < 5 and t <= expected[-1]+3)
            if r[0] != item or r[2] != 0x7ffe or r[7] != held or r[13] != 2:
                raise ValueError(f'{item:04X} unexpected actor or input at {t}')
    for t in range(first, pickup):
        for j in (5, 10, 12, 15):
            if room[t][j] != town[t][j]:
                raise ValueError(f'{item:04X} mismatch at {t} in field {j}')


def instruments(a, b, c, d):
    import csv
    with (Path(__file__).resolve().parents[1]/'docs'/'instruments.csv').open() as f:
        items = [int(row['item'], 16) for row in csv.DictReader(f)]
    if len(items) != 35 or len(set(items)) != 35:
        raise ValueError('Unexpected instrument list')
    items.append(items[0])
    for offset, (room, town) in enumerate(((b, d), (a, c))):
        for run in (999, 1015, 1603):
            name = f'Pa{run}.bin'
            attacks(read(room/name, 1800), read(town/name, 1800), (0x2ab7, 0x2be4)[offset], 1640)
        for batch in range(3):
            name = f'Pa{1002+batch}.bin'
            indoor, outdoor = read(room/name, 6240), read(town/name, 6240)
            for slot in range(6):
                i = 1040*slot
                attacks(indoor[i:i+1040], outdoor[i:i+1040], items[12*batch+2*slot+offset], 940)
    print('35 instruments verified across 276 paired attacks including dispatcher and quiet HUD retests')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--instruments', action='store_true', help='Include repeated note timing')
    args = parser.parse_args()
    if args.instruments:
        instruments(*args.profiles)
    a, b, c, d = args.profiles
    for folder in args.profiles:
        dense(read(folder / 'Pa962.bin', 2300))
    for room, town, item in ((a, c, 0x2be4), (b, d, 0x2ab7)):
        compare_walk(read(room / 'Pa958.bin', 1800), read(town / 'Pa958.bin', 1800))
        durations = [notes(read(directory / 'Pa959.bin', 1800), item) for directory in (room, town)]
        print(f'{item:04X} voice durations in room and town {durations}')
    print('Four dense trials, two walking comparisons and 32 instrument starts verified')


if __name__ == '__main__':
    main()
