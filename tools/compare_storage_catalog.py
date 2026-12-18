"""Validate the last eligible storage tap against a room run for each catalog ID."""
import argparse
import csv
from pathlib import Path

import numpy as np

from compare_drawer_poses import check, joints, starts


def read(folder, run, count):
    logs = [np.fromfile(folder/f'{name}{run}.bin', dtype='<u4').reshape(count, 880, 16)
            for name in ('Pa', 'Arms', 'Frames')]
    base, pose, _ = logs
    if (np.any(base[:, :, 1].ravel() != np.arange(count*880))
            or np.any(pose[:, :, 1] != base[:, :, 1])
            or np.any(pose[:, :, 4] != base[:, :, 4])
            or np.any(pose[:, :, 3] != base[:, :, 15])):
        raise ValueError(f'R{run} sample mismatch in {folder}')
    return logs


def compare(room, town, item):
    a, p, f = room
    b, q, g = town
    for log in (a, b):
        if (np.any(log[:, 0] != item) or log[454, 8] or not log[454, 9] or log[-1, 9]
                or tuple(log[-1, 7:9]) != (1, 1) or np.any(log[455:472, 15] != 1)
                or log[472, 15] or log[675, 11] != 1):
            raise ValueError('fixture or inventory')
    win = slice(455, 675)
    if (not np.any(a[win, 10] == 61) or not np.any(a[win, 11] == 3)
            or np.any(a[win, [4, 5, 10, 11, 15]] != b[win, [4, 5, 10, 11, 15]])):
        raise ValueError('menu or animation')
    sounds = starts(p[win])
    if len(sounds) < 2 or sounds != starts(q[win]):
        raise ValueError('cue')
    end = 530+np.flatnonzero(a[530:675, 4] == 12)[0]
    active = slice(456, end-1)
    if (not b[455, 14] or np.any(b[active, 14]) or not b[675, 14]
            or np.any(b[455:675, 7]) or np.any(a[455:675, 7] != 1)
            or np.any(f[active, 2] != g[active, 2])):
        raise ValueError('equipment or frame')
    peak = np.abs(joints(p)[459:end]-joints(q)[459:end]).max()
    if not peak < .001:
        raise ValueError(f'hand error {peak}')
    return peak


def priority(folder, run):
    contacts = resumed = 0
    for directory in folder:
        count = 6400 if run == 1523 else 3200
        rows = np.fromfile(directory/f'Pa{run}.bin', dtype='<u4').reshape(count, 16)
        if (np.any(rows[:, 1] != np.arange(count)) or not rows[455, 9]
                or rows[-1, 9] or tuple(rows[-1, 7:9]) != (1, 1)):
            raise ValueError(f'R{run} missing placement or recovery')
        for i in range(19 if run == 1523 else 8):
            start = 455+300*i
            sample = rows[start:start+160]
            if sample[1, 2] & 2:
                if sample[1, 3] != 196 or (np.any(sample[:, 10] == 61) != (i < 17)):
                    raise ValueError(f'R{run} storage dispatch {i}')
                resumed += 1
            else:
                if (run == 1523 or sample[1, 3] not in (15, 58)
                        or not np.any(sample[:, 3] == 15) or np.any(sample[:, 10])
                        or np.any(sample[:, 11] != 1) or np.any(sample[:, 8])):
                    raise ValueError(f'R{run} unexpected interruption {i}')
                contacts += 1
    print(f'R{run} standing before handler {contacts}, furniture dispatch {resumed}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    args = parser.parse_args()
    with (Path(__file__).resolve().parents[1]/'docs/storage-variants.csv').open() as file:
        catalog = [int(row['item'], 16) for row in csv.DictReader(file)]
    if len(catalog) != 107 or len(set(catalog)) != 107:
        raise ValueError('Incomplete storage catalog')
    # The final trial repeats the first dresser as a control with the other tool.
    order = catalog + catalog[:1]
    priority(args.profiles[:4], 1523)
    priority(args.profiles[:4], 1524)
    priority(args.profiles[4:], 1525)
    checked = {}
    for offset, run in enumerate((1519, 1520)):
        for column in range(2):
            folder = offset*4+column
            left, right = [read(args.profiles[j], run, 27) for j in (folder, folder+2)]
            for j, (room, town) in enumerate(zip(zip(*left), zip(*right))):
                item = order[offset*54+column+2*j]
                if town[0][0, 6] != (0x3351, 0x3359)[column]:
                    raise ValueError(f'R{run} {item:04X} wrong tool')
                if item == 0x3094:
                    # The original outdoor input went straight to standing.
                    # Require a complete new tap sweep with each tool.
                    b = town[0]
                    if (b[456, 3] != 15 or np.any(b[455:655, 4] != 12)
                            or np.any(b[455:655, 10]) or np.any(b[455:655, 11] != 1)
                            or b[-1, 9] or tuple(b[-1, 7:9]) != (1, 1)):
                        raise ValueError('Unexpected 3094 interruption')
                    for i in (4, 5):
                        peak = check(1522, args.profiles[i], args.profiles[i+2], item)
                        checked[item] = max(checked.get(item, 0), peak)
                    continue
                if item == 0x2de7:
                    # The house already contained this ID. The initial
                    # sampler followed that same actor even after pickup.
                    if (not room[0][0, 9] or room[0][-1, 9] != room[0][0, 9]
                            or room[0][-1, 8] != 1 or town[0][-1, 9]):
                        raise ValueError('Unexpected duplicate setup')
                    for i in range(2):
                        repeat = [tuple(r[0] for r in read(args.profiles[n], 1521, 1))
                                  for n in (i, i+2)]
                        original = repeat[0][0][0, 13]
                        if (not original or np.any(repeat[0][0][:, 9] == original)
                                or repeat[1][0][0, 13]):
                            raise ValueError('Expected the original actor only indoors')
                        peak = compare(*repeat, item)
                        checked[item] = max(checked.get(item, 0), peak)
                    continue
                try:
                    peak = compare(room, town, item)
                except ValueError as error:
                    raise ValueError(f'R{run} {item:04X} {error}') from error
                checked[item] = max(checked.get(item, 0), peak)
    if set(checked) != set(catalog):
        raise ValueError('Missing comparison')
    print(f'{len(checked)} storage IDs, peak hand error {max(checked.values()):.6f}')


if __name__ == '__main__':
    main()
