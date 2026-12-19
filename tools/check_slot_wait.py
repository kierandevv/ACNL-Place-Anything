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


def checked_request(previous, row, records):
    """The pool check precedes footprint validation. A blocked cushion can leave nearby."""
    event = row[10]
    if not previous or event >> 28 != 4 or event & 255:
        return event
    k = event >> 8 & 255
    if k >= len(records) or records[k][0] != 0x2d42:
        return event
    bit = 1 << k
    old = previous[8] | previous[9] << 32
    nearby = row[8] | row[9] << 32
    if (old ^ nearby != bit or nearby & bit or previous[3:5] != row[3:5]
            or (row[3] | row[4] << 32) & bit):
        return event
    # The shared visitor queue also covers loose snowballs. An increase
    # proves deferral, but the compact trace cannot identify the obstacle.
    if 0 < (row[13] & 255) <= 4 and row[13] == previous[13]+1:
        return 0
    if not 0 < (row[13] >> 8 & 255) <= 4 or row[13] != previous[13]+256:
        return event
    x, z = records[k][1:3]
    dx = max(abs(row[1] - (32*x+16))-16, 0)
    dz = max(abs(row[2] - (32*z+16))-16, 0)
    return 0 if dx*dx + dz*dz < 225 else event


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
        request = checked_request(rows[t-1] if t else None, r, records)
        queue.update(t, r[8] | r[9] << 32, live, drawn, request, records)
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


def pressure_streaks(rows, window=TURN):
    """Consecutive removals after model refusal, independent of request changes."""
    length = 0
    for t in window:
        row = rows[t]
        event = row[10]
        if event >> 31:
            old = (event >> 16 & 255) - 1
            before = rows[t-1][3] | rows[t-1][4] << 32
            after = row[3] | row[4] << 32
            if (not t or not event & (1 << 30) or not 0 <= old < 48
                    or before & ~after != 1 << old or after & ~before):
                raise ValueError('Inconsistent pressure removal')
            if event & 255 == 53:
                length += 1
                continue
        if length:
            yield length
            length = 0
    if length:
        yield length


def close_windows(rows, records, window=TURN):
    """Count uninterrupted missing matrices within three tiles, including unfinished waits."""
    since = {}
    for t in window:
        row = rows[t]
        x, z = int(row[1]//32), int(row[2]//32)
        drawn = row[5] | row[6] << 32
        for k, record in records.items():
            if not drawn >> k & 1 and distance(record, x, z) <= 3:
                since.setdefault(k, t)
            elif k in since:
                yield k, since.pop(k), t
    for k, start in since.items():
        yield k, start, window.stop


def first_retry_difference(control, trial):
    """Compare actor decisions, excluding the separately sampled structure opening."""
    requests = []
    for t, (old, row) in enumerate(zip(control, trial, strict=True)):
        if old[:12] != row[:12] or old[13:] != row[13:]:
            ev = row[10]
            k = ev >> 8 & 255
            before = (1 << 30) | (k << 8) | 53
            if (old[:3] != row[:3] or old[10] != before or not ev >> 31
                    or ev & 255 != 53 or requests != [before, before]):
                raise ValueError(f'Drift before repeated model denial at {t}')
            return t, k, (ev >> 16 & 255)-1
        if row[10] & (1 << 30):
            requests = requests[-1:] + [row[10]]
    return None


def check_obstructed_retries(root):
    # Independent repeats. Do not splice matching towns into a synthetic run.
    blocked = {(2590, 'Y'): (214, 26, 2281), (2591, 'U'): (226, 16, 1908)}
    for run in (2590, 2591):
        for mode, lab in enumerate('ABCDUVYZ'):
            records = check_recovery(root, run, lab)
            if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
                raise ValueError('Emulator memory error')
            raw = path(root, run, lab, 'Pa').read_bytes()
            reference = path(root, 2589, lab, 'Pa').read_bytes()
            if (run, lab) == (2591, 'A'):
                rows = list(ROW.iter_unpack(raw))
                if raw[:58*ROW.size] != reference[:58*ROW.size] or rows[58][1:3] == (864, 912):
                    raise ValueError('Unexpected position drift')
                if inspect(rows, mode, records, Counter())[2]:
                    raise ValueError('Missed endpoint')
            elif (run, lab) in blocked:
                t, k, joined = blocked[run, lab]
                bit = 1 << k
                rows = list(ROW.iter_unpack(raw))
                if (len(rows) != 4200 or raw[:t*ROW.size] != reference[:t*ROW.size]
                        or rows[t-1][13] & 255 or rows[t][13] & 255 != 1
                        or rows[t-1][8] ^ rows[t][8] != bit
                        or not rows[t][10] & (1 << 30) or rows[t][10] >> 8 & 255 != k
                        or any(r[3] & bit for r in rows[:joined]) or not rows[joined][3] & bit
                        or not rows[joined+1][5] & bit):
                    raise ValueError(f'Unexpected obstruction or recovery in R{run} {lab}')
            elif raw != reference:
                raise ValueError(f'Unexpected R{run} divergence {lab}')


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


def check_control(root):
    for lab in 'ABCDUVYZ':
        def samples(v):
            return ROW.iter_unpack(path(root, v, lab, 'Pa').read_bytes())
        matched = True
        for t, (reference, control, trial) in enumerate(zip(
                samples(2579), samples(2582), samples(2581), strict=True)):
            # Forecast diagnostics replace the structure opening in word 12.
            if reference[:12] != control[:12] or reference[13:] != control[13:]:
                raise ValueError(f'Control drift {lab} at {t}')
            if matched and (trial[:12] != control[:12] or trial[13:] != control[13:]):
                if trial[10] >> 28 != 13 or trial[10] & 255 != 53 or trial[:3] != control[:3]:
                    raise ValueError(f'Drift before first replacement {lab} at {t}')
                matched = False


def check_tight_pool(rows, kib, *, expected_refusals=0):
    """Validate the private 176 KiB stage allocation, device flags and fallback lifetime."""
    allocated = False
    for t, row in enumerate(rows):
        flags = row[13]
        size = flags >> 22 & 511
        if flags & 0x80060000 or bool(flags & (1 << 16)) != (t >= 3):
            raise ValueError('Stage fixture, model, link or power mismatch')
        if size:
            if size != kib or not flags & (1 << 20) or row[12] < 128*1024:
                raise ValueError('Unexpected fallback size or reserve')
            allocated = True
        elif allocated or flags & (3 << 20) or (t >= 3 and row[12] != 367776):
            raise ValueError('Unexpected stage opening or lost pool')
        ready = row[14]
        for k in range(4, 12):
            if ready >> k & 1 and not ready >> ((k-4)//2) & 1:
                raise ValueError('Ready child without ready support')
    if kib and sum(r[10] & 255 == 53 for r in rows) != expected_refusals:
        raise ValueError('Unexpected model refusal count with tight fallback')
    if allocated != bool(kib):
        raise ValueError('Missing fallback')
    # Leave the player and visitor counters for the common route checks.
    return [r[:13] + (r[13] & 65535,) + r[14:] for r in rows]


def straight(root, run):
    gaps = Counter()
    low = stops = 0
    minimum = 32
    for mode, lab in enumerate('ABCDUVYZ'):
        records = check_recovery(root, run, lab)
        rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
        if len(rows) != 4200 or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Straight route length or memory error')
        if run == 2636 and lab in 'AB':
            if lab == 'A':
                check_tight_pool(rows, 216)
                if (not any(r[13] & 255 and r[10] >> 8 & 255 == 43 for r in rows)
                        or any((r[14] | r[15] << 32) != (0x0f0f18c63335 ^ (1 << 43))
                               for r in rows[810::840])):
                    raise ValueError('Expected queued record 43')
            elif (rows[1454][12] != 146592 or rows[1455][12] != 126112
                  or min(r[12] for r in rows[70:]) != 126112):
                raise ValueError('Expected stage margin failure')
            print('Excluded straight trial', run, lab)
            continue
        if run in (2602, 2630, 2636, 2638):
            expected = 17 if (run, lab) == (2630, 'Z') else 0
            rows = check_tight_pool(rows, 216, expected_refusals=expected)
            if expected and sum(r[10] >> 31 and r[10] & 255 == 53 for r in rows) != 14:
                raise ValueError('Different R2630 removal count')
        for t, row in enumerate(rows):
            leg, tick = divmod(t, 420)
            east = (mode+leg) % 2 == 0
            moving = 70 <= tick < 310 and (row[1] < 1590 if east else row[1] > 874)
            direction = (1 if east else 2) if moving else 0
            if (row[0] != t | mode << 16 | direction << 28 or row[13] & 0x80100000
                    or not math.isfinite(row[1]) or not math.isfinite(row[2])):
                raise ValueError(f'Straight route or actor mismatch {run} {lab} {t}')
            live = row[3] | row[4] << 32
            drawn = row[5] | row[6] << 32
            ready = row[14] | row[15] << 32
            count = row[7].bit_count()
            if live >> 48 or live.bit_count() != count or drawn & ~live or ready & ~drawn:
                raise ValueError('Invalid straight route masks')
            if t >= 70:
                minimum = min(minimum, count)
                low += count < 16
                x, z = int(row[1]//32), int(row[2]//32)
                for k in bits(((1 << 48)-1) & ~drawn):
                    d = distance(records[k], x, z)
                    if d <= 3:
                        gaps[d] += 1
            if tick == 390:
                expected = 0xf0f0e739cfff if east else 0x0f0f18c63335
                reached = row[1] > 1580 if east else row[1] < 900
                if not reached or live != expected or ready != expected:
                    raise ValueError(f'Straight stop mismatch {run} {lab} {t}')
                stops += 1
    if run in (2602, 2636, 2638) and any(gaps[d] for d in range(3)):
        raise ValueError('Close gap on tight straight route')
    print('Straight', run, stops, minimum, low, [gaps[d] for d in range(4)])


def verify(root, run):
    delays = []
    refused = Counter()
    frames = Counter()
    gaps = Counter()
    streaks = Counter()
    close = Counter()
    stops = at_limit = low = 0
    for mode, lab in enumerate('ABCDUVYZ'):
        records = check_recovery(root, run, lab)
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Emulator memory error')
        rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
        if run in (2600, 2601, 2629, 2631):
            rows = check_tight_pool(rows, 0 if run == 2600 else 216)
        obstruction = {(2629, 'Y'): (11, 34), (2631, 'Z'): (18, 25)}.get((run, lab))
        if obstruction:
            t, k = obstruction
            if (len(rows) != 4200 or rows[t][10] >> 8 & 255 != k
                    or not rows[t][13] & 255 or rows[t-1][13] & 255):
                raise ValueError('Expected queued footprint')
            print('Excluded occupied footprint', run, lab, k)
            continue
        queue, metrics, missed = inspect(rows, mode, records, gaps)
        streaks.update(pressure_streaks(rows))
        close.update(end-start for _, start, end in close_windows(rows, records))
        expected = [390, 810, *range(1440, 3540, 380)] if (run, lab) == (2556, 'V') else []
        if (run, lab) == (2594, 'C'):
            expected = [390]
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
        if run in (2584, 2585, 2586, 2589):
            base = {2585: 2580, 2589: 2588}.get(run, 2579)
            control = ROW.iter_unpack(path(root, base, lab, 'Pa').read_bytes())
            first = first_retry_difference(control, rows)
            expected_first = {
                2585: {'A': (2124, 33, 14), 'C': (2124, 33, 14), 'Y': (1401, 33, 29)},
                2589: {'C': (2505, 33, 14), 'V': (3074, 33, 14)},
            }
            if first != expected_first.get(run, {}).get(lab):
                raise ValueError(f'Unexpected first retry difference {run} {lab} {first}')
        if run == 2558:
            check_delay(rows)
        print(run, lab, *metrics, len(turns), len(queue.cancelled), len(queue.near),
              sum(t in TURN for t, _, _ in queue.transfers))
    if sum(length*n for length, n in close.items()) != sum(gaps.values()):
        raise ValueError('Missing matrix totals disagree')
    if run == 2601 and (stops != 96 or at_limit != 96 or low or
                        any(v for (d, phase), v in gaps.items() if d <= 2)):
        raise ValueError('Tight pool turn regression')
    print('Longest close gap, windows over 60, excess samples', max(close, default=0),
          sum(n for length, n in close.items() if length>60),
          sum((length-60)*n for length, n in close.items() if length>60))
    print('Twelve records at 30 matrices, full stops, updates below 16', stops, at_limit, low)
    print('Model removals, streak lengths', sum(n*c for n, c in streaks.items()), dict(sorted(streaks.items())))
    for d in range(4):
        print('Distance', d, *(gaps[d, phase] for phase in ('outside', 'unselected', 'requested', 'matrix')))
    print('Turn admissions', len(delays), 'refusals', dict(refused), 'all matrices', dict(frames))
    for name, values in zip(('selection', 'pool', 'combined'), zip(*delays)):
        print(name, *(percentile(values, p) for p in (50, 95, 100)), sum(values))


if __name__ == '__main__':
    for run in (2598, 2599, 2602, 2630, 2636, 2638):
        straight(Path(sys.argv[1]), run)
    check_control(Path(sys.argv[1]))
    check_obstructed_retries(Path(sys.argv[1]))
    for run in (*range(2553, 2559), 2577, 2579, *range(2580, 2590), 2594, 2595, 2596, 2597, 2600, 2601, 2629, 2631):
        verify(Path(sys.argv[1]), run)
