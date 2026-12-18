"""Audit paired Display, tap and pickup traces. Keep private capture files local."""
import argparse
import csv
from pathlib import Path

from compare_eject import read


def sounds(row):
    return set(row[7:9])-{0}


def onsets(rows, start, end):
    return [(i, cue) for i in range(start, end) for cue in sorted(sounds(rows[i])-sounds(rows[i-1]))]


def validate(rows, pickup, run, index):
    item = rows[0][0]
    if rows[0][2] != item or any(r[0] != item for r in rows):
        return 'fixture'
    def expected(t):
        if run in (1291, 1298) and 368 <= t < 373:
            return 1
        if run == 1311 and index >= 24 and 306 <= t < 315:
            return 0x10000001
        length = {1304: (5, 14, 36), 1311: (5, 14, 46)}
        hold = length[run][index//12] if run in length else 5
        return int(280 <= t < 280+hold)

    if rows[pickup][3] != 2048 or any(rows[t][3] != expected(t) for t in range(260, pickup)):
        return 'input'
    actor = rows[260][9]
    if not actor or rows[0][9] or any(r[9] != actor or r[5] != 2 or r[2] != 0x7ffe
                                     for r in rows[260:pickup+1]):
        return 'placement'
    if (rows[pickup+1][5] != 6 or rows[-1][9] or
            any(r[2] != item for r in rows[pickup+1:])):
        return 'pickup'
    return ''


def compare(room, town, pickup, run, index):
    if room[0][0] != town[0][0]:
        raise ValueError('Mismatched items')
    for name, rows in [('room', room), ('town', town)]:
        error = validate(rows, pickup, run, index)
        if error:
            return [name+' '+error]+['']*5
    diff = lambda j, start, end: sum(x[j] != y[j] for x, y in zip(room[start:end], town[start:end]))
    taps = diff(4, 260, pickup)
    pickup_clips = diff(4, pickup, len(room))
    state = sum((x[6] & 255) != (y[6] & 255) for x, y in zip(room[260:pickup], town[260:pickup]))
    cues = onsets(room, 260, pickup) != onsets(town, 260, pickup)
    live = sum(sounds(x) != sounds(y) for x, y in zip(room[260:pickup], town[260:pickup]))
    status = 'review' if taps or pickup_clips or state or cues else 'duration' if live else 'match'
    return [status, taps, pickup_clips, state, int(cues), live]


def batch(folders, run, count, length, pickup):
    logs = [read(path/f'Pa{run}.bin', count*length) for path in folders]
    for j in range(count):
        for col in range(2):
            room, town = [logs[i][j*length:(j+1)*length] for i in (col, col+2)]
            yield [f'{room[0][0]:04X}', run, col+2*j, *compare(room, town, pickup, run, col+2*j)]


def repeat_sounds(folders):
    logs = [read(folder/'Pa1317.bin', 6*1840) for folder in folders]
    durations = {}
    for j in range(6):
        for k in range(2):
            room, town = [logs[i][1840*j:1840*(j+1)] for i in (k, k+2)]
            item = room[0][0]
            cue = {0x2d7c: 0x100093c, 0x2d7d: 0x100093c, 0x2e7b: 0x100093d}[item]
            for name, rows in [('room', room), ('town', town)]:
                if (rows[0][0] != item or rows[1741][2] != item or rows[-1][9]
                        or any(r[2] != 0x7ffe or r[5] != 2 for r in rows[260:1741])
                        or onsets(rows, 260, 1740) != [(286+72*i, cue) for i in range(20)]):
                    raise ValueError(f'{item:04X} repeat mismatch in {name}')
                for t in range(286, 1720, 72):
                    duration = next(i for i in range(1, 72) if cue not in sounds(rows[t+i]))
                    durations.setdefault((item, name), []).append(duration)
    if len(durations) != 6 or any(len(v) != 80 for v in durations.values()):
        raise ValueError('Incomplete repeat set')
    for (item, name), v in sorted(durations.items()):
        print(f'{item:04X} {name} {min(v)}-{max(v)} mean {sum(v)/len(v):.3f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs=12, type=Path, help='A B C D U V Y Z 0 1 2 3 trace directories')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    repeat_sounds(args.folders[4:8])
    rows = list(batch(args.folders[4:8], 1291, 40, 520, 450))
    for run in range(1292, 1298):
        rows.extend(batch(args.folders[4:8], run, 38 if run == 1297 else 40, 400, 330))
    if len({r[0] for r in rows}) != 556:
        raise ValueError('Unexpected trial set')
    rows.extend(batch(args.folders[:4], 1298, 6, 520, 450))
    rows.extend(batch(args.folders[8:], 1304, 18, 520, 450))
    fixed = list(batch(args.folders[:4], 1311, 18, 520, 450))
    missed = {r[0] for r in rows if r[3] == 'review'}
    if (len(missed) != 12 or any(r[3] != 'match' for r in fixed)
            or any({r[0] for r in fixed[i:i+12]} != missed for i in (0, 12, 24))):
        raise ValueError('Unexpected decoration response')
    rows.extend(fixed)
    if len({r[0] for r in rows if r[3] in ('match', 'duration')}) != 556:
        raise ValueError('Some items have no valid comparison')
    with args.output.open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['item', 'run', 'index', 'status', 'reach clip differences',
                         'pickup clip differences', 'state differences', 'different cue starts',
                         'live cue differences'])
        writer.writerows(rows)


if __name__ == '__main__':
    main()
