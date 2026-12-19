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
        self.transfers = []

    def update(self, t, nearby, live, drawn, admission, records=None):
        added = live & ~self.live
        if drawn & ~live or (self.live | nearby | live) >> 48:
            raise ValueError('Invalid record set')
        transfer = bool(admission & (1 << 29))
        if transfer and not admission & (1 << 30):
            raise ValueError('Transfer without pool request')
        if admission & (1 << 30):
            selected = (admission >> 8) & 255
            status = admission & 255
            if not (nearby & ~self.live) >> selected & 1:
                raise ValueError('Unexpected pool request')
            self.first.setdefault(selected, t)
            if status and t in TURN:
                self.refused[status] += 1
            if transfer:
                old = ((admission >> 16) & 255)-1
                if (status != 53 or admission >> 31 or not admission & (1 << 28) or
                        old < 0 or self.live & ~live != 1 << old or
                        not drawn & (1 << selected) or not records or
                        records[old][0] != 0x2d42 or records[selected][0] != 0x2d42 or
                        records[old][3:] != records[selected][3:]):
                    raise ValueError('Invalid cushion transfer')
                self.transfers.append((t, old, selected))
            if added != (0 if status and not transfer else 1 << selected):
                raise ValueError('Admission and live records disagree')
        elif added:
            raise ValueError('Missing pool request')
        for k in bits(added):
            start = self.near.pop(k, t)
            request = self.first.pop(k)
            self.closed.append((t, k, request-start, t-request))
            if not transfer:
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
    missed = []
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
        if r[10] & (1 << 29) and (not t or r[7] != rows[t-1][7]):
            raise ValueError('Transfer changed slot occupancy')
        queue.update(t, r[8] | r[9] << 32, live, drawn, r[10], records)
        if not (math.isfinite(r[1]) and math.isfinite(r[2])):
            raise ValueError('Invalid player position')
        if t < 1260 and t % 420 == 390:
            right = (t//420+mode) % 2 == 0
            if (right and r[1] < 1580) or (not right and r[1] > 900):
                missed.append(t)
        if t in TURN:
            x, z = int(r[1]//32), int(r[2]//32)
            for k in bits(((1 << 48)-1) & ~drawn):
                d = distance(records[k], x, z)
                if d <= 3:
                    gaps[d, gap_phase(queue, k)] += 1
            leg, tick = divmod(t-1260, 190)
            right = (leg+mode) % 2
            short = r[1] < 1460 if right else r[1] > 1210
            expected = (1 if right else 2) if tick < 180 and short else 0
            if r[0] >> 28 != expected:
                raise ValueError('Turn input mismatch')
            if tick == 180 and short:
                missed.append(t)
            minimum = min(minimum, count)
            below += count < 16
            full += tick == 180 and count == 32
            changes += bool(r[10] & (1 << 28))
    if queue.pending:
        raise ValueError('No final matrix')
    return queue, (minimum, below, full, changes), missed


def check_delay(rows):
    denied = {}
    for t, r in enumerate(rows):
        event = r[10]
        if not event & (1 << 30):
            continue
        k = event >> 8 & 255
        status = event & 255
        if not status:
            denied.pop(k, None)
        if event & (1 << 29):
            if k not in denied or t - denied.pop(k) < 300:
                raise ValueError('Premature cushion transfer')
        elif status == 53 and not (event >> 16 & 255):
            denied.setdefault(k, t)


def percentile(samples, p):
    return sorted(samples)[(len(samples)*p+99)//100-1]


def verify(root, run):
    delays = []
    refused = Counter()
    frames = Counter()
    gaps = Counter()
    stops = at_limit = low = 0
    for mode, lab in enumerate('ABCDUVYZ'):
        records = check_recovery(root, run, lab)
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Emulator memory error')
        rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
        queue, metrics, missed = inspect(rows, mode, records, gaps)
        expected = [390, 810, *range(1440, 3540, 380)] if (run, lab) == (2556, 'V') else []
        if missed != expected:
            raise ValueError(f'Unexpected missed endpoints R{run} {lab} {missed}')
        if missed:
            print('Disturbed walk', run, lab, missed)
        stops += sum(r[14] & 0xfff == 0xfff for r in rows[1440:3540:190])
        at_limit += metrics[2]
        low += metrics[1]
        refused.update(queue.refused)
        frames.update(queue.frames)
        turns = [(a, b, a+b) for t, k, a, b in queue.closed if t in TURN]
        delays.extend(turns)
        if run not in (2556, 2557, 2558) and queue.transfers:
            raise ValueError('Unexpected reuse')
        if run == 2558:
            check_delay(rows)
        print(run, lab, *metrics, len(turns), len(queue.cancelled), len(queue.near),
              sum(t in TURN for t, _, _ in queue.transfers))
    print('Twelve records at 30 matrices, full stops, updates below 16', stops, at_limit, low)
    for d in range(4):
        print('Distance', d, *(gaps[d, phase] for phase in ('outside', 'unselected', 'requested', 'matrix')))
    print('Turn admissions', len(delays), 'refusals', dict(refused), 'all matrices', dict(frames))
    for name, values in zip(('selection', 'pool', 'combined'), zip(*delays)):
        print(name, *(percentile(values, p) for p in (50, 95, 100)), sum(values))


if __name__ == '__main__':
    for run in (*range(2553, 2559), 2577, 2579):
        verify(Path(sys.argv[1]), run)
