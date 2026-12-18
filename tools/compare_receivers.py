"""Compare native two-tap furniture captures, never raw addresses."""
import argparse
import csv
from pathlib import Path
import sys

import catalog
from compare_display import blocks, edges


GROUPS = {
    'receivers': (41, 42, 46, 48, 57, 58, 59, 60),
    'appliances': (8, 9, 10),
    'instruments': (45,),
    'triggers': (3, 4),
    'switches': (2, 6, 7, 61, 63),
}
SWITCHES = GROUPS['appliances'] + GROUPS['switches'] + (41, 42, 48)


def samples(paths):
    result = {}
    for path in paths:
        for rows in blocks(path.read_bytes()):
            item = rows[0][0]
            if len(rows) != 800 or item in result:
                raise ValueError(f'Partial or duplicate trial {item:04X}')
            if rows[0][2] != item or rows[-1][2] != item or rows[-1][9]:
                raise ValueError(f'Pocket transfer failed {item:04X}')
            window = rows[272:650]
            actor = window[0][9]
            for i, row in enumerate(window):
                if not actor or row[9] != actor or row[12] != 2 or row[2] != 0x7ffe or row[8]:
                    raise ValueError(f'Actor or pocket changed at {item:04X} +{i}')
                if row[15] != int(i < 5 or 190 <= i < 195):
                    raise ValueError(f'Unexpected input at {item:04X} +{i}')
            if any(window[i][4] != 159 for i in (2, 192)):
                raise ValueError(f'Missing player reach {item:04X}')
            result[item] = window
    return result


def activity(rows, kind):
    if kind == 45:
        # Instruments use a separate voice. A cached furniture cue is
        # unrelated to its note, and the next word is not a second voice.
        return sum(bool(row[5]) for row in rows)
    return sum(bool(row[5] or row[6]) for row in rows)


def starts(rows):
    return [i+1 for i, row in enumerate(rows) if row[5] and (not i or not rows[i-1][5])]


def report(house, town, kinds, output):
    if house.keys() != kinds.keys() or town.keys() != kinds.keys():
        raise ValueError('Expected a paired trial for every floor model in the selected group')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('item', 'kind', 'clip differences', 'house switch', 'town switch',
                     'house cached cues', 'town cached cues', 'house live updates', 'town live updates'))
    failed = False
    for item, kind in sorted(kinds.items()):
        a, b = house[item], town[item]
        clips = sum(x[4] != y[4] for x, y in zip(a, b))
        # Passive clocks have no switch field. Some reuse the byte for other data.
        states = [edges(s, 13) if kind in SWITCHES + GROUPS['triggers'] else '' for s in (a, b)]
        if kind in SWITCHES:
            for window in (a, b):
                if window[0][13] == window[189][13] or window[0][13] != window[-1][13]:
                    raise ValueError(f'Incomplete switch cycle {item:04X}')
        if kind in GROUPS['triggers']:
            # Long effects can still be playing at the second press.
            # Accept the indoor response, but require a real first activation.
            for window in (a, b):
                if window[0][13] or not any(row[13] for row in window[:190]):
                    raise ValueError(f'Missing trigger activation {item:04X}')
        cues = [edges(s, 14, hex_id=True) for s in (a, b)]
        if kind == 45:
            if any(starts(s) != [2, 192] for s in (a, b)):
                raise ValueError(f'Missing, late or repeated note {item:04X}')
            cues = ['', '']
        live = [activity(s, kind) for s in (a, b)]
        writer.writerow((f'{item:04X}', kind, clips, *states, *cues, *live))
        # A missing bank can still produce a short-lived handle. Flag
        # large losses for inspection, retaining exact counts in the CSV.
        failed |= bool(clips or states[0] != states[1] or live[1]*2 < live[0])
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--house', type=Path, nargs='+', required=True)
    parser.add_argument('--town', type=Path, nargs='+', required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--group', choices=GROUPS, default='receivers')
    args = parser.parse_args()
    data = args.catalog.read_bytes()
    kinds = {int(r[0], 16): r[3] for r in catalog.checklist(data, catalog.audit(data))
             if r[1] in ('candidate', 'large trial') and r[3] in GROUPS[args.group]}
    sys.exit(report(samples(args.house), samples(args.town), kinds, sys.stdout))
