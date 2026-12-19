"""Measure continuous nearby windows and actual pool requests on EUR WA turns."""
from collections import Counter
from pathlib import Path
import struct
import math
import sys

from check_cluster_walk import check_recovery, distance
from check_snow_route import path

ROW = struct.Struct('<Iff13I')
TURN = range(1260, 3540)


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask ^= bit


class Queue:
    def __init__(self):
        self.near = {}
        self.first = {}
        self.pending = {}
        self.live = 0
        self.closed = []
        self.cancelled = []
        self.frames = []
        self.refused = Counter()

    def update(self, t, nearby, live, drawn, admission):
        added = live & ~self.live
        if drawn & ~live or (self.live | nearby | live) >> 48:
            raise ValueError('Invalid record set')
        if admission & (1 << 30):
            selected = (admission >> 8) & 255
            status = admission & 255
            if not (nearby & ~self.live) >> selected & 1:
                raise ValueError('Unexpected pool request')
            self.first.setdefault(selected, t)
            if status and t in TURN:
                self.refused[status] += 1
            if added != (0 if status else 1 << selected):
                raise ValueError('Admission and live records disagree')
        elif added:
            raise ValueError('Missing pool request')
        for k in bits(added):
            start = self.near.pop(k, t)
            request = self.first.pop(k)
            self.closed.append((t, k, request-start, t-request))
            self.pending[k] = t
        for k, start in list(self.pending.items()):
            if drawn >> k & 1:
                self.frames.append(t-start)
                del self.pending[k]
            elif not live >> k & 1:
                raise ValueError('Retired before first matrix')
        for k in list(self.near):
            if not nearby >> k & 1:
                self.cancelled.append((t, k, t-self.near.pop(k)))
                self.first.pop(k, None)
        for k in bits(nearby & ~live):
            self.near.setdefault(k, t)
        self.live = live


def gap_phase(queue, k):
    if k in queue.pending:
        return 'matrix'
    if k in queue.first:
        return 'requested'
    if k in queue.near:
        return 'unselected'
    return 'outside'


def inspect(rows, mode, records, gaps):
    if len(rows) != 4200:
        raise ValueError('Incomplete trace')
    queue = Queue()
    minimum = 32
    below = full = changes = 0
    for t, r in enumerate(rows):
        if r[0] & 0x0fffffff != (mode << 16) | t or r[13] & 0x80100000:
            raise ValueError('Identity, actor or pool mismatch')
        live = r[3] | r[4] << 32
        drawn = r[5] | r[6] << 32
        ready = r[14] | r[15] << 32
        count = r[7].bit_count()
        if live.bit_count() != count or ready & ~drawn:
            raise ValueError('Inconsistent slot or matrix count')
        queue.update(t, r[8] | r[9] << 32, live, drawn, r[10])
        if t in TURN:
            if not (math.isfinite(r[1]) and math.isfinite(r[2])):
                raise ValueError('Invalid player position')
            x, z = int(r[1]//32), int(r[2]//32)
            for k in bits(((1 << 48)-1) & ~drawn):
                d = distance(records[k], x, z)
                if d <= 3:
                    gaps[d, gap_phase(queue, k)] += 1
            leg, tick = divmod(t-1260, 190)
            right = (leg+mode) % 2
            short = r[1] < 1460 if right else r[1] > 1210
            expected = (1 if right else 2) if tick < 180 and short else 0
            if r[0] >> 28 != expected or (tick == 180 and short):
                raise ValueError('Turn input or endpoint mismatch')
            minimum = min(minimum, count)
            below += count < 16
            full += tick == 180 and count == 32
            changes += bool(r[10] & (1 << 28))
    if queue.pending:
        raise ValueError('No final matrix')
    return queue, (minimum, below, full, changes)


def percentile(samples, p):
    return sorted(samples)[(len(samples)*p+99)//100-1]


def verify(root, run):
    delays = []
    refused = Counter()
    frames = Counter()
    gaps = Counter()
    for mode, lab in enumerate('ABCDUVYZ'):
        records = check_recovery(root, run, lab)
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Emulator memory error')
        rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
        queue, metrics = inspect(rows, mode, records, gaps)
        refused.update(queue.refused)
        frames.update(queue.frames)
        turns = [(a, b, a+b) for t, k, a, b in queue.closed if t in TURN]
        delays.extend(turns)
        print(run, lab, *metrics, len(turns), len(queue.cancelled), len(queue.near))
    for d in range(4):
        print('Distance', d, *(gaps[d, phase] for phase in ('outside', 'unselected', 'requested', 'matrix')))
    print('Turn admissions', len(delays), 'refusals', dict(refused), 'all matrices', dict(frames))
    for name, values in zip(('selection', 'pool', 'combined'), zip(*delays)):
        print(name, *(percentile(values, p) for p in (50, 95, 100)), sum(values))


if __name__ == '__main__':
    for run in (2553, 2554):
        verify(Path(sys.argv[1]), run)
