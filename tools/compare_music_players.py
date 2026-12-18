"""Check the R571 placement, stereo playback and pickup cycles."""
import argparse
from pathlib import Path

from catalog import STEREO_CYCLES
from compare_display import ROW
from compare_drag import value


def load(path):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != 12*680:
        raise ValueError(f'Incomplete trace {path}')
    return rows


def compare(town, house, items):
    for k, item in enumerate(items):
        offset = k*680
        for scene in (town, house):
            rows = scene[offset:offset+680]
            source, handle, obj = rows[296][6:9]
            if source >= (38 if scene is town else 48) or not handle or not obj:
                raise ValueError(f'{item:04X} missing source')
            for t, row in enumerate(rows):
                pocket = 0x7ffe if 138 <= t < 561 else item
                state = 1 if 280 <= t < 296 else 7 if 296 <= t < 540 else 0
                if row[:3] != (item, t, pocket) or row[5] != state:
                    raise ValueError(f'{item:04X} inventory or state at {t}')
                if state == 7 and row[6:9] != (source, handle, obj):
                    raise ValueError(f'{item:04X} playback interrupted at {t}')
                if t >= 540 and row[7]:
                    raise ValueError(f'{item:04X} handle survived stop at {t}')
        for i in range(offset+296, offset+540):
            if town[i][9:] != house[i][9:]:
                raise ValueError(f'{item:04X} mixer difference at {i-offset}')


def check_fade(rows, items):
    for k, item in enumerate(items):
        for t, row in enumerate(rows[k*680:(k+1)*680]):
            target = .1875 if 297 <= t < 541 else 1.
            if row[:2] != (item, t) or value(row[10]) != target:
                raise ValueError(f'{item:04X} theme target at {t}')
            if (t < 297 or 309 <= t < 541 or t >= 571) and value(row[9]) != target:
                raise ValueError(f'{item:04X} theme did not settle at {t}')
            if row[5] != (1 if 280 <= t < 296 else 7 if 296 <= t < 540 else 0):
                raise ValueError(f'{item:04X} playback state at {t}')
            if row[2] != (0x7ffe if 138 <= t < 561 else item):
                raise ValueError(f'{item:04X} inventory at {t}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs=4, help='town1 house1 town2 house2')
    parser.add_argument('--fade', action='store_true', help='use four R576 town traces')
    args = parser.parse_args()
    if args.fade:
        for i, path in enumerate(args.files):
            check_fade(load(path), STEREO_CYCLES[i//2])
        print('48 playback cycles lowered and restored the theme')
        raise SystemExit
    for k, items in enumerate(STEREO_CYCLES):
        compare(load(args.files[k*2]), load(args.files[k*2+1]), items)
    print('24 stereo cycles matched, including 5856 paired playback samples')
