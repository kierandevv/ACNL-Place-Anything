"""Compare instrumented dialogue reaches on EUR Welcome amiibo in Azahar."""
import argparse
from pathlib import Path

from compare_eject import read

EMPTY = 0x7ffe
HOLDS = (1, 5, 12, 17, 18)
MODELS = ((0x2ca1, 0x2ca8), (0x3015, 0x2f92), (0x30cb, 0x3084),
          (0x3016, 0x3078), (0x3079, 0x307a), (0x307b, 0x307c), (0x307d, 0x2ca4))


def check_hold(rows, start, length):
    # The first update is sampled before the game sees the A press.
    end = start + 540
    trial = rows[start:end]
    for offset, row in enumerate(trial):
        if bool(row[7] & 1) != (offset < length):
            raise ValueError(f'Wrong A duration at {start+offset}')
        if row[2] != EMPTY or row[3] or row[13] != 2:
            raise ValueError(f'Unexpected pocket, menu or actor at {start+offset}')
    if trial[0][14] != 6 or trial[-1][14] != 6:
        raise ValueError(f'Player still busy at {start}')
    if length == 18:
        if (any(r[12] != 159 for r in trial[2:21])
                or any(r[14] not in (98, 99, 196) for r in trial[1:20])
                or any(r[14] != 6 for r in trial[20:])):
            raise ValueError(f'Failed sustained grab at {start}')
        return
    first = max(2, length) + 1
    if (any(r[14] not in (98, 196) for r in trial[1:first])
            or trial[first][14] != 15 or trial[first][12] != 159):
        raise ValueError(f'Missing reach or late handoff at {start}')


def validate(rows, item):
    if (any(row[0] != item for row in rows) or rows[330][2] != item
            or rows[3370][2] != EMPTY or rows[3371][2] != item
            or rows[-1][2] != item or rows[-1][14] != 6):
        raise ValueError('Failed Display or pickup')
    for i, length in enumerate(HOLDS):
        check_hold(rows, 640 + 540*i, length)


def sounds(rows, start):
    result = []
    for t in range(start, start+540):
        for channel in (6, 11):
            cue = rows[t][channel]
            if cue and rows[t-1][channel] != cue:
                result.append((t-start, cue))
    return result


def opening(item, length):
    if length == 18:
        return None
    entry = max(2, length)+1
    if item == 0x2ca1:
        return entry+1, 0x10008a0
    if item == 0x2ca8:
        return entry+2, 0x1000948
    if item == 0x2ca4:
        return entry+1, 0x1000960
    if item == 0x2f92:
        return entry+2, 0x1000996
    if item in (0x30cb, 0x3084):
        return None
    return entry+2, 0x100098e if item in (0x3016, 0x3078) else 0x100098c



def compare(house, town):
    item = house[0][0]
    for trial in (house, town):
        validate(trial, item)
    for k, length in enumerate(HOLDS):
        start = 640 + k*540
        cue = opening(item, length)
        for rows in (house, town):
            sequence = sounds(rows, start)
            if cue and (not sequence or sequence[0] != cue):
                raise ValueError(f'Wrong opening sound at {start}')
            if length == 18 and sequence:
                raise ValueError('Sound during a sustained grab')
    mismatches = {}
    for t in range(630, len(house)):
        a, b = house[t], town[t]
        if (a[2], a[3], a[7], a[12], a[13]) != (b[2], b[3], b[7], b[12], b[13]):
            raise ValueError(f'Pocket, menu, input, clip or actor at {t}')
        if (196 if a[14] in (98, 99, 67) else a[14]) != b[14]:
            mismatches['action'] = mismatches.get('action', 0) + 1
        fields = {0x2ca1: (4, 5), 0x2ca8: (4, 5), 0x2f92: (4, 10),
                  0x30cb: (9,), 0x3084: (4, 8), 0x2ca4: (4,)}.get(item, (4, 8))
        if any(a[field] != b[field] for field in fields):
            mismatches['state'] = mismatches.get('state', 0) + 1
        for j in (6, 11):
            if a[j] != b[j]:
                start = (a[j] and a[j] != house[t-1][j]) or (b[j] and b[j] != town[t-1][j])
                key = 'onset' if start else 'handle'
                mismatches[key] = mismatches.get(key, 0) + 1
    return mismatches


def stone_response(rows, start, length):
    """Check the chosen branch independently of random tip selection."""
    trial = rows[start:start+540]
    begins = max(2, length) + 5
    message = min(r[10] for r in trial)
    if message not in (0, 1):
        raise ValueError(f'Unknown stone response at {start}')
    expected = [] if message else [(begins, 0x1000128)]
    if sounds(rows, start) != expected:
        raise ValueError(f'Wrong bounce cue at {start}')
    show = begins if message else begins + 31
    idle = next((i for i in range(show, 540) if trial[i][14] == 6), 540)
    if idle <= show or idle == 540:
        raise ValueError(f'Missing stone dialogue at {start}')
    for i, row in enumerate(trial):
        if (row[4] != int(begins <= i < show)
                or row[8] != int(begins - 3 <= i < idle)
                or row[10] != (message if show <= i < idle else 0xffffffff)):
            raise ValueError(f'Stone animation or message at {start+i}')
    return message


def wish_response(rows, start, length):
    trial = rows[start:start+540]
    cue = opening(0x2ca8, length)
    if sounds(rows, start) != [cue]:
        raise ValueError(f'Unexpected bamboo sound at {start}')
    phases = [(i, row[5]) for i, row in enumerate(trial) if i == 0 or row[5] != trial[i-1][5]]
    if [p for i, p in phases] != [0, 1, 2, 3, 4, 5, 0]:
        raise ValueError(f'Missing bamboo phase at {start}')
    _, reach, sound, silent, waiting, close, idle = (i for i, p in phases)
    if (reach != cue[0]-1 or sound != cue[0] or silent-sound not in (18, 19)
            or trial[silent-2][6] != cue[1]
            or trial[silent-1][6] or waiting != silent+1 or idle != close+16):
        raise ValueError(f'Bamboo cue or release at {start}')
    for i, row in enumerate(trial):
        if row[4] != (idle-i-1 if close <= i < idle else 0):
            raise ValueError(f'Bamboo countdown at {start+i}')
        if i >= reach and row[14] != (15 if i < idle else 6):
            raise ValueError(f'Bamboo player release at {start+i}')
    return idle


def follow_up(profiles, strict):
    a, b, c, d = profiles
    for run, item, house, town in ((946, 0x30cb, b, d), (947, 0x3015, b, d),
                                   (947, 0x2f92, a, c)):
        rows = [read(folder / f'Pa{run}.bin', 3520) for folder in (house, town)]
        if rows[0][0][0] != item:
            raise ValueError(f'Unexpected model R{run}')
        diff = compare(*rows)
        print(f'R{run} {item:04X} differences {diff}')
        if any(key != 'handle' or strict for key in diff):
            raise ValueError(f'Service mismatch R{run}')
    fallback = read(c / 'Pa946.bin', 3520)
    validate(fallback, 0x30cb)
    for start in range(640, 2800, 540):
        if fallback[start+117][14] != 15 or fallback[start+118][14] != 6:
            raise ValueError('Manual description did not close as expected')

    counts = [[0, 0], [0, 0]]
    wishes = [{}, {}]
    for run in (943, 944, 945, 948, 949, 950):
        stone = [read(folder / f'Pa{run}.bin', 3520) for folder in (b, d)]
        bamboo = [read(folder / f'Pa{run}.bin', 3520) for folder in (a, c)]
        for index, rows in enumerate(stone):
            validate(rows, 0x3084)
            for k, length in enumerate(HOLDS[:-1]):
                counts[index][stone_response(rows, 640+540*k, length)] += 1
        for index, rows in enumerate(bamboo):
            validate(rows, 0x2ca8)
            for k, length in enumerate(HOLDS[:-1]):
                idle = wish_response(rows, 640+540*k, length)
                wishes[index][idle] = wishes[index].get(idle, 0) + 1
        sd, bd = compare(*stone), compare(*bamboo)
        print(f'R{run} raw differences Stone {sd}, bamboo {bd}')
        if 'onset' in bd or (strict and ('handle' in bd or 'handle' in sd)):
            raise ValueError(f'Audio difference R{run}')
    if any(0 in counts_for_scene for counts_for_scene in counts):
        raise ValueError('Missing bounce or tip coverage')
    print('Wish idle offsets by scene', wishes)
    print('Stone bounce and tip counts by scene', counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--strict-audio', action='store_true', help='Also require identical handle release')
    parser.add_argument('--follow-up', action='store_true', help='Check R943–950 instead')
    args = parser.parse_args()
    if args.follow_up:
        follow_up(args.profiles, args.strict_audio)
        return
    a, b, c, d = args.profiles
    failures = []
    for run, models in enumerate(MODELS, 932):
        for item, folders in zip(models, ((b, d), (a, c))):
            pair = (read(folder / f'Pa{run}.bin', 3520) for folder in folders)
            try:
                house, town = pair
                differences = compare(house, town)
                if any(key != 'handle' or args.strict_audio for key in differences):
                    failures.append(f'R{run} {item:04X}')
                print(f'R{run} {item:04X} five presses, differences {differences}')
            except ValueError as exc:
                failures.append(f'R{run} {item:04X} {exc}')
    if failures:
        raise SystemExit('Unmatched trials ' + ', '.join(failures))


if __name__ == '__main__':
    main()
