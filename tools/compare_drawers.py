"""Compare drawer-specific 16-word captures described in docs/timing.md."""
import argparse
import csv
from pathlib import Path
import sys

from compare_display import blocks, edges

ITEMS = {0x29E0, 0x29E1, 0x29EB, 0x29F6, 0x2A38, 0x2C3E, 0x2C6E}


def read(path, variants=False):
    result = {}
    lengths = (520,) if variants else (1060, 1100)
    for rows in blocks(path.read_bytes()):
        item = rows[0][0]
        if item in result or len(rows) not in lengths:
            raise ValueError(f'Unexpected storage trial {item:04X}')
        if rows[0][2] != item or rows[272][2] != 0x7FFE or rows[-1][2] != item:
            raise ValueError(f'Pocket transfer failed for {item:04X}')
        result[item] = rows
    if variants and len(result) != 107:
        raise ValueError('Expected 107 different storage models')
    if not variants and result.keys() != ITEMS:
        raise ValueError('Expected seven dressers')
    return result


def compare(house, town, output):
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('item', 'approach', 'house states', 'house menu', 'house cues',
                     'clip errors', 'state errors', 'menu errors', 'cue errors',
                     'gain errors', 'handle differences'))
    failed = False
    if house.keys() != town.keys():
        raise ValueError('Different sets of storage models')
    for item in sorted(house):
        a, b = house[item], town[item]
        if len(a) != len(b):
            raise ValueError('Different test sequences')
        repeat = len(a) == 1100
        labels = ('early', 'long', 'normal') if repeat else ('front', 'rear', 'left', 'right')
        if len(a) == 520:
            labels = ('front',)
        for i, label in enumerate(labels):
            start = 272 + i * (240 if repeat else 170)
            end = start + (123 if len(a) == 520 else 215 if repeat else 155)
            r, s = a[start:end], b[start:end]
            opens = repeat or i == 0
            for window in (r, s):
                menus = {x[8] for x in window}
                states = [x[13] for j, x in enumerate(window) if not j or window[j-1][13] != x[13]]
                if menus != ({0, 61} if opens else {0}) or states != ([1, 2, 3, 0, 1] if opens else [1]):
                    raise ValueError(f'Incomplete drawer cycle {item:04X} {label}')
                starts = [j for j, x in enumerate(window) if x[15] and (not j or not window[j-1][15])]
                expected = [9, next(j for j, x in enumerate(window) if not x[13])] if opens else []
                if starts != expected:
                    raise ValueError(f'Unexpected drawer sound timing {item:04X} {label}')
            errors = [sum(x[k] != y[k] for x, y in zip(r, s)) for k in (4, 13, 8, 14, 9)]
            handles = sum(bool(x[15]) != bool(y[15]) for x, y in zip(r, s))
            writer.writerow((f'{item:04X}', label, edges(r, 13), edges(r, 8),
                             edges(r, 14, hex_id=True, skip_initial=True), *errors, handles))
            failed |= any(errors)
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('house', type=Path)
    parser.add_argument('town', type=Path)
    parser.add_argument('--variants', action='store_true', help='107 front-only captures')
    args = parser.parse_args()
    sys.exit(compare(read(args.house, args.variants), read(args.town, args.variants), sys.stdout))
