"""Compare the EUR WA tabletop catalog against paired private Azahar observations."""
import argparse
import csv
from pathlib import Path

import catalog
from compare_drag import value
from compare_eject import read
from compare_selector import tabletop_models

SETUP = 260
SPAN = 540
ROWS = SETUP+32*SPAN
NO_TAP = {20, 38, 39, 47, 79, 80, 83}


def items(data):
    candidates = [r for r in catalog.checklist(data, catalog.audit(data)) if 'upper' in r[6]]
    if len(candidates) != 442:
        raise ValueError('Unexpected tabletop catalog')
    return sorted(candidates, key=lambda r: (r[3] == 1, r[3], r[0]))


def samples(a, b, col, begin, end):
    return sum(x[col] != y[col] for x, y in zip(a[begin:end], b[begin:end]))


def cues(row):
    return sorted((row[7], row[8]))


def pair(room, town):
    return (samples(room, town, 4, 15, 260), samples(room, town, 4, 260, 450),
            samples(room, town, 5, 260, 450),
            sum(cues(a) != cues(b) for a, b in zip(room[260:450], town[260:450])),
            samples(room, town, 4, 450, SPAN))


def check_trial(rows, item, kind, height):
    if len(rows) != SPAN:
        return 'short'
    parent, child, slot = rows[275][10], rows[275][9], rows[275][11]
    if not parent or not child or slot >= 48 or child == parent:
        return 'attachment'
    for t, r in enumerate(rows):
        live = 138 <= t < 461
        if r[0] != item or r[6] != kind or r[10] != parent:
            return f'table@{t}'
        if r[2] != (0x7ffe if 138 <= t < 454 else item):
            return f'pocket@{t}'
        if r[9] != (child if live else 0) or (live and r[11] != slot):
            return f'child@{t}'
        phase = 999 if not live else 0 if t < 184 else 1 if t == 184 else 2 if t < 454 else 6
        if r[12] != phase:
            return f'state@{t}'
        if 250 <= t < 450 and abs(value(r[13])-height) > .001:
            return f'height@{t}'
        if 454 <= t < 461 and abs(value(r[14])-(460-t)/7) > .00001:
            return f'scale@{t}'
        if 450 <= t < 454 and r[15] != 2048:
            return f'pickup input@{t}'
        if t >= 450 and r[4] != (166 if 452 <= t < 482 else 12):
            return f'pickup@{t}'
        if 280 <= t < 450 and r[15] != int(kind not in NO_TAP and t < 285):
            return f'tap@{t}'
    return 'ok'


def inventory_controls(profiles):
    for n, folder in profiles.items():
        rows = read(folder/'Pa1041.bin', 2300)
        for start in range(360, 1561, 400):
            end = 218 if n in 'AB' else (221 if n == 'C' and start == 1560 else 220)
            if rows[start][7] != 1024 or rows[start+195][7] != 2:
                raise ValueError('Wrong inventory control input')
            for t in range(230):
                if rows[start+t][12] != (26 if 2 <= t < end else 12):
                    raise ValueError(f'Unexpected inventory close in {n} at {start+t}')


def clock_ticks(rows):
    starts = [(i, cue) for i in range(205, 450) for cue in cues(rows[i])
              if cue in (0x1000860, 0x1000861, 0x1000862) and cue not in cues(rows[i-1])]
    if len(starts) < 7 or any(not 28 <= b[0]-a[0] <= 32 for a, b in zip(starts, starts[1:])):
        raise ValueError(f'Clock cadence mismatch for {rows[0][0]:04X}')
    return {cue for _, cue in starts}


def result(room, town, entry):
    item, _, _, kind, shape, family, _ = entry
    for location, rows, height in (('room', room, 24), ('town', town, 136)):
        status = check_trial(rows, int(item, 16), kind, height)
        if status != 'ok':
            raise ValueError(f'{item} {location} {status}')
    for t, (a, b) in enumerate(zip(room, town)):
        if a[15] != b[15] or a[14] != b[14]:
            raise ValueError(f'{item} input or scale differs at {t}')
        if t < 260 and a[4] != b[4] and not (233 <= t <= 235 and a[4] == 12 and b[4] == 26):
            raise ValueError(f'{item} unexpected pocket difference at {t}')
    close, interaction, state, sound, pickup = pair(room, town)
    if kind in (57, 58, 59) and clock_ticks(room) != clock_ticks(town):
        raise ValueError(f'{item} clock sound mismatch')
    if pickup or close not in (2, 3):
        raise ValueError(f'{item} unexpected pickup or inventory timing')
    return (item, kind, shape, family, int(kind not in NO_TAP), close,
            interaction, state, sound, pickup)


def audit(data, profiles, count=7):
    catalog_rows = items(data)
    records = []
    for batch in range(count):
        traces = {k: read(folder/f'Pa{1092+batch}.bin', ROWS) for k, folder in profiles.items()}
        for i in range(64):
            index = batch*64+i
            entry = catalog_rows[index % len(catalog_rows)]
            offset = SETUP+(i//2)*SPAN
            rows = [traces[k][offset:offset+SPAN] for k in ('BD' if i % 2 else 'AC')]
            row = result(*rows, entry)
            if index < len(catalog_rows):
                records.append(row)
    return records


def contacts(profiles):
    for folder in profiles:
        rows = read(folder/'Pa1100.bin', 3500)
        for start, item in ((0, 0x3085), (540, 0x308c), (1340, 0x3085), (1880, 0x308c)):
            upper = start >= 1340
            contact = 454 if upper else 451
            for t, r in enumerate(rows[start:start+SPAN]):
                if r[0] != item or r[2] != (0x7ffe if 138 <= t < contact else item):
                    raise ValueError(f'{item:04X} changed ownership at {t}')
                if t < 260:
                    continue
                held = 1 if 280 <= t < 285 else 2048 if 450 <= t < 454 else 0
                clip = 159 if upper and 282 <= t < 288 else 12
                if 452 <= t < (482 if upper else 478):
                    clip = 166 if upper else 37
                if r[4] != clip or r[15] != held:
                    raise ValueError(f'{item:04X} grip or pickup at {t}')
                if t < 450 and (r[5] or not r[9] or (r[11] < 48) != upper
                                or bool(r[10]) != upper or any(r[7:9])):
                    raise ValueError(f'{item:04X} unexpected contact effect or layer at {t}')


def cue_starts(rows):
    return [(t, cue) for t in range(260, 960) for cue in cues(rows[t])
            if cue and cue not in cues(rows[t-1])]


def motors(profiles):
    floor = (0x2b3c, 0x2c2a, 0x2c3f, 0x2c7b, 0x2d0e, 0x2d2a, 0x2d9b,
             0x2e9c, 0x2ee3, 0x2efd, 0x2f38, 0x3038, 0x306b, 0x309c)
    upper = (0x309c, 0x2c2a, 0x2b3c)
    for i in range(2):
        a, b = [read(p/'Pa1104.bin', 10660) for p in profiles[i::2]]
        for j, item in enumerate(floor[i::2]+upper):
            start = 1040*j + (260 if j >= 7 else 0)
            room, town = [rows[start:start+1040] for rows in (a, b)]
            for t in range(260, 960):
                x, y = room[t], town[t]
                if (any(r[0] != item or r[2] != 0x7ffe or r[6] != 7 or not r[9]
                        or (r[11] < 48) != (j >= 7) for r in (x, y))
                        or x[4:6] != y[4:6] or x[13:] != y[13:]):
                    raise ValueError(f'Motor timing {item:04X} at {t}')
            for t in (280, 450, 620, 790):
                if not room[t][15] or room[t+6][5] == room[t][5]:
                    raise ValueError(f'Missed motor tap {item:04X} at {t}')
            starts = cue_starts(room)
            if (not starts or starts != cue_starts(town)
                    or any(rows[-1][2] != item or rows[-1][9] for rows in (room, town))):
                raise ValueError(f'Motor sound or pickup {item:04X}')


def tabletop_services(profiles):
    pairs = (0x2d42, 0x3010, 0x309a, 0x309b, 0x2ca3, 0x2ca3, 0x2f92, 0x3015,
             0x3016, 0x3078, 0x3079, 0x307a, 0x307b, 0x307c, 0x307d, 0x30cb)
    for i in range(2):
        a, b = [read(p/'Pa1105.bin', 8100) for p in profiles[i::2]]
        for j, item in enumerate(pairs[i::2]):
            start = SETUP+980*j
            room, town = [rows[start:start+980] for rows in (a, b)]
            for t in range(260, 980):
                x, y = room[t], town[t]
                if (any(r[0] != item or r[2] != (0x7ffe if t < 884 else item)
                        or not r[10] or (t < 880 and r[11] >= 48) for r in (x, y))
                        or x[4:6] != y[4:6] or x[15] != y[15]):
                    raise ValueError(f'Incorrect reach, pickup or state {item:04X} at {t}')
                if 280 <= t < 285 and x[15] != 1:
                    raise ValueError('Missing tap')
                if 882 <= t < 912 and y[4] != 166:
                    raise ValueError('Incorrect upper pickup')
                if item == 0x2ca3:
                    for row, original in ((x, room), (y, town)):
                        if row[14] != original[260][14]-int(t >= 286):
                            raise ValueError('Incorrect piggy bank debit')
                if item == 0x30cb:
                    # The town profile does not have the reader applet.
                    if ((x[3] == 15) != (286 <= t < 449)
                            or (y[3] == 15) != (286 <= t < 403)):
                        raise ValueError('Unexpected manual fallback timing')
                elif (x[3] == 15) != (y[3] == 15):
                    raise ValueError(f'Dialogue timing mismatch at {t}')
            if j >= 3 and any(r[286][3] != 15 or r[820][3] != 6 for r in (room, town)):
                raise ValueError('Failed console/manual entry or cancellation')
            if cue_starts(room) != cue_starts(town):
                raise ValueError(f'Cue start mismatch on {item:04X}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metadata', type=Path, help='Local EUR Item.bin')
    parser.add_argument('profiles', nargs=8, type=Path, help='A B C D U V Y Z trace folders')
    parser.add_argument('--csv', type=Path, help='Export the original observations before fixes')
    args = parser.parse_args()
    profiles = dict(zip('ABCD', args.profiles[:4]))
    inventory_controls(profiles)
    results = audit(args.metadata.read_bytes(), profiles)
    if len(results) != 442 or len({r[0] for r in results}) != 442:
        raise ValueError('Incomplete or repeated tabletop observations')
    if args.csv:
        with args.csv.open('w', newline='', encoding='utf-8') as output:
            writer = csv.writer(output, lineterminator='\n')
            writer.writerow(('item', 'kind', 'shape', 'family', 'tap', 'pocket clip differences',
                             'interaction clip differences', 'actor byte differences',
                             'cue differences', 'pickup clip differences'))
            writer.writerows(sorted(results))
    # Keep the original failures visible, and check each fix separately.
    for row in results:
        if row[6] and row[0] not in ('3085', '308C'):
            raise ValueError(f'Unexpected interaction clip difference {row[0]}')
        if row[7] and row[0] != '2EA0':
            raise ValueError(f'Unexpected actor byte difference {row[0]}')
    print(f'{len(results)} paired placements and pickups, {sum(r[4] for r in results)} paired taps')
    print('Original interaction clip differences', [r[0] for r in results if r[6]])
    print('Original actor byte differences', [r[0] for r in results if r[7]])
    print('Original cue differences', sum(bool(r[8]) for r in results))
    tabletop_services(args.profiles[4:])
    print('Cushions, piggy bank, console cancellations and reader fallback passed')
    for run in (1106, 1107):
        tabletop_models(args.profiles[:4], run, run == 1107)
    print('13 tabletop stereos passed near and far')
    motors(args.profiles[4:])
    print('14 floor and three tabletop motors passed')
    contacts(args.profiles[4:])
    print('Heart and Rupee floor and tabletop reach checks passed')


if __name__ == '__main__':
    main()
