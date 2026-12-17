"""Report game-thread intervals recorded by build.ps1 -Benchmark."""
import argparse
import csv
from math import ceil
from pathlib import Path
from statistics import median
from struct import Struct
import sys

WINDOW = Struct('<188I')
GRAPHICS_WINDOW = Struct('<192I')
FIELDS = ('active', 'slots', 'stage_bytes', 'model_bytes', 'median_ms', 'p95_ms',
          'p99_ms', 'over_50ms', 'over_100ms', 'a_free', 'b_free', 'a_aligned', 'b_aligned')


def intervals(ticks, clock):
    if not ticks or min(ticks) <= 0 or clock <= 0:
        raise ValueError('Invalid timing data')
    ms = sorted(t * 1000 / clock for t in ticks)
    def percentile(p):
        return ms[ceil(len(ms) * p / 100) - 1]
    return (round(median(ms), 3), round(percentile(95), 3), round(percentile(99), 3),
            sum(t > 50 for t in ms), sum(t > 100 for t in ms))


def windows(data):
    if not data:
        raise ValueError('Missing benchmark window')
    offset = 0
    while offset < len(data):
        version = data[offset:offset+4]
        layout = {b'APB1': WINDOW, b'APB2': GRAPHICS_WINDOW}.get(version)
        if not layout or len(data) - offset < layout.size:
            raise ValueError('Invalid or incomplete benchmark window')
        row = layout.unpack_from(data, offset)
        offset += layout.size
        _, size, active, slots, stage, models, clock, reserved = row[:8]
        if (size != 180 or not 0 <= active <= slots <= 38
                or not slots or reserved or clock != 268123480):
            raise ValueError('Unexpected benchmark header')
        graphics = row[8:-180]
        if graphics and (graphics[2] > graphics[0] or graphics[3] > graphics[1]):
            raise ValueError('Aligned block exceeds free graphics space')
        yield (active, slots, stage, models, *intervals(row[-180:], clock),
               *(graphics or (None,) * 4))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    args = parser.parse_args()
    try:
        rows = list(windows(args.capture.read_bytes()))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    report = csv.writer(sys.stdout, lineterminator='\n')
    report.writerow(FIELDS)
    report.writerows(rows)
