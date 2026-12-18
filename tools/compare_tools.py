"""Check furniture priority and native tool controls in private Azahar traces."""
import argparse
from pathlib import Path

from compare_eject import read

TOOLS = (0x3351, 0x3355, 0x3359, 0x334d, 0x335d, 0x3361, 0x3365)
VARIANTS = (0x334c, 0x334e, 0x334f, 0x3358, 0x335a, 0x335b, 0x3359)
CONTROL = TOOLS[:2]+TOOLS[3:]+TOOLS[2:3]
SPAN = 1120


def fixture(rows, item, tool, town, pickup, control=False):
    for t, row in enumerate(rows):
        in_pocket = t < 138 or t >= (456 if pickup else 991)
        equipped = town and 286 <= t < 651
        if (row[0] != item or row[6] != tool or row[8] != int(in_pocket)
                or row[7] != int(t >= 265 and not equipped)):
            raise ValueError(f'{item:04X} with {tool:04X} inventory at {t}')
        if 455 <= t < 460 and row[15] != (2048 if pickup else 1):
            raise ValueError('Missing input')
    if town and bool(rows[454][14] & 1) != (0x334c <= tool <= 0x334f or 0x3358 <= tool <= 0x335b):
        raise ValueError('Unexpected tool arm flag')
    if (not rows[454][9] or rows[-1][9] or (not control and rows[457][4] != (37 if pickup else 159))):
        raise ValueError('Missing actor, hand pose or removal')


def interactions(room, town, item, tool, pickup):
    fixture(room, item, tool, False, pickup)
    fixture(town, item, tool, True, pickup)
    # The D-pad changes facing only in town. Compare after the paired
    # approach, before putting the tool away, then from the second approach.
    for t in range(425, SPAN):
        if 650 <= t < 788:
            continue
        a, b = room[t], town[t]
        if a[4:6] != b[4:6] or a[11:13] != b[11:13] or bool(a[9]) != bool(b[9]):
            raise ValueError(f'{item:04X} with {tool:04X} animation or actor at {t}')
    if not pickup and (room[461][11] == room[455][11] or room[826][11] == room[820][11]):
        raise ValueError('Missed switch')


def controls(before, after, item, tool):
    for rows in (before, after):
        fixture(rows, item, tool, True, False, control=True)
        if rows[456][3] in (6, 196) or rows[455][11] != rows[600][11]:
            raise ValueError('Did not use the tool')
    for t in range(425, 650):
        if before[t][3:9] != after[t][3:9] or before[t][11:] != after[t][11:]:
            raise ValueError(f'{item:04X} free tool action {tool:04X} changed at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    args = parser.parse_args()
    folders = dict(zip('ABCDUVYZ', args.profiles))
    for run, pairs, tools, count in ((1161, ('AC', 'BD'), TOOLS, 14),
                                     (1163, ('AC', 'BD'), TOOLS, 14),
                                     (1164, ('UY', 'VZ'), VARIANTS, 14),
                                     (1162, ('UY', 'VZ'), CONTROL, 7)):
        for item, pair in zip((0x2c40, 0x2b22), pairs):
            logs = [read(folders[n]/f'Pa{run}.bin', count*SPAN) for n in pair]
            for j in range(count):
                a, b = (log[j*SPAN:(j+1)*SPAN] for log in logs)
                if run == 1162:
                    controls(a, b, item, tools[j])
                else:
                    interactions(a, b, item, tools[j%7], j >= 7)
        print(f'R{run} passed {2*count} pairs')


if __name__ == '__main__':
    main()
