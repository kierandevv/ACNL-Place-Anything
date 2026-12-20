"""Compare dual table obstructions on the EUR WA private Azahar routes."""
import argparse
import struct
from itertools import groupby
from pathlib import Path

from check_mixed_tables import mask, point, read_tables, tables
from check_mixed_registry import ROW, verify_recovery
from check_obstacle_recovery import phase


# Additional natural obstructions in the winter fixture. These traces
# stay separate from the comparison with just the two controlled visitors.
SNOW = {(4472, 'B'): 0, (4474, 'Z'): 38, (4504, 'A'): 31,
        (4522, 'V'): 18, (4570, 'V'): 15, (4940, 'B'): 18, (5002, 'Y'): 22,
        (5012, 'B'): 42, (5126, 'U'): 10, (5150, 'V'): 17, (5040, 'C'): 46}


SNOW_RETURN = {
    (4522, 'V'): 2764, (4570, 'V'): 4519, (5040, 'C'): 242,
    (5126, 'U'): 4262, (5150, 'V'): 3877,
}


def tv_losses(rows):
    """Link a missing draw/readiness interval to an actual removal of the powered TV."""
    tv = 1 << 21
    losses = []
    for absent, group in groupby(rows[2520:], lambda r: not (mask(r, 19) & mask(r, 25) & tv)):
        if not absent:
            continue
        start = next(group)
        code = start[56]
        tick = start[3]
        victim = ((code >> 16) & 255) - 1
        if (code >> 30 != 3 or victim != 21 or (code & 255) != 53 or start[48] != 2
                or not mask(rows[tick-1], 10) & tv or mask(start, 10) & tv):
            raise ValueError(f'Unexpected TV loss at {tick}')
        losses.append((tick, (code >> 8) & 255, 1 + sum(1 for _ in group)))
    return losses


def compare_masked_input(root, rows, label, earlier, bits):
    """Keep runs with raw input separate and compare to a clean replay."""
    secondary, pressure = (208, 176) if label == 'C' else (204, 180)
    control = read_tables(root, earlier, bits, label, 764, secondary, pressure)[0]
    intervals = {'U': ((594, 606), (637, 648)), 'V': ((590, 602), (633, 644)),
                 'C': ((369, 380), (412, 423)), 'Y': ((479, 490), (521, 532))}
    for tick, (a, b) in enumerate(zip(rows, control, strict=True)):
        expected = 256 if any(lo <= tick <= hi for lo, hi in intervals[label]) else 0
        if (a[16] or b[16] != expected or a[:16] != b[:16] or a[17:] != b[17:]):
            raise ValueError(f'R{earlier} {label} masked input comparison at {tick}')


def verify_tv_source(rows, losses=(), *, handoff=None, programme=None, source_changes=()):
    """One native TV audio call per poll after the switch, except known losses."""
    # Word 62 packs the call count and the audio channel. From R5374
    # (except R5384/86) the high byte also records the shown programme.
    # The other fields latch the last call, so only inspect them on a call.
    missing = {t for start, _, length in losses
               for t in range(start+1, start+length+2)}
    resumed = {start+length+2 for start, _, length in losses}
    resumed.update(source_changes)
    if handoff is not None:
        resumed.add(handoff)
    source = None
    for r in rows:
        t = r[3]
        calls = r[62] & 65535
        if calls != int(t >= 567 and t not in missing):
            raise ValueError(f'TV update count {calls} at {t}')
        if not calls:
            continue
        if ((r[62] >> 16) & 255) != 12 or not r[31] or point(r, 8)[0] != 1008.0:
            raise ValueError(f'Unexpected TV channel or position at {t}')
        switched = handoff is not None and t >= handoff
        if programme is not None and r[62] >> 24 != programme[int(switched)]:
            raise ValueError(f'Wrong programme at {t}')
        if handoff is not None or programme is not None:
            start = handoff if switched else 567
            cycle = 2861 if programme and programme[int(switched)] == 14 else 601
            if r[9] != (t-start) % cycle:
                raise ValueError(f'TV animation reset at {t}')
        if source is not None and (source != r[31]) != (t in resumed):
            raise ValueError(f'TV source continuity at {t}')
        source = r[31]


def model_bank(row, slot):
    # Two bits per native allocator slot. Zero means absent, 1/2/3 primary/secondary/spare.
    return (row[45 + slot//16] >> (2*(slot % 16))) & 3


def verify_bank_route(rows):
    # Native bank numbers are independent of actor-table indices.
    prior = {}
    records = {}
    pending = 0
    # A retired record leaves the live mask one update before its bank is free.
    for r in rows:
        live = mask(r, 10)
        active = {k: model_bank(r, k) for k in range(38) if model_bank(r, k)}
        if len(active) != r[30] or r[47] >> 12:
            raise ValueError(f'Allocation count at {r[3]}')
        for k, pool in active.items():
            if prior.get(k, pool) != pool:
                raise ValueError(f'Live bank {k} changed pool at {r[3]}')
        prior = active
        born = active.keys() - records.keys()
        lost = records.keys() - active.keys()
        held = sum(1 << k for k in records.values())
        new = live & ~held
        gone = pending
        pending = (held & ~live) & ~gone
        if (live & gone or len(born) != new.bit_count() or len(born) > 1 or
                sum(1 << records[i] for i in lost) != gone):
            raise ValueError(f'Bank changes inconsistent with actor changes at {r[3]}')
        for i in lost:
            del records[i]
        for i in born:
            records[i] = new.bit_length()-1
            selected = 3 if r[60] & 2 else 2 if r[49] else 1
            if active[i] != selected:
                raise ValueError(f'Unexpected bank at {r[3]}')

    if pending:
        raise ValueError('Incomplete bank release at end of walk')


def read_openings(path):
    data = path.read_bytes()
    pos = 0
    for tick in (*range(4370, 4426), *range(5240, 5286)):
        if pos+16 > len(data):
            raise ValueError(f'Missing heap snapshot at {tick}')
        t, offset, size, count = struct.unpack_from('<4I', data, pos)
        pos += 16
        if (t != tick or offset >= 4096 or size != 764*1024 or count >= 254
                or pos+8*count > len(data)):
            raise ValueError(f'Invalid heap snapshot at {tick}')
        blocks = list(struct.iter_unpack('<2I', data[pos:pos+8*count]))
        pos += 8*count
        end = 152
        openings = []
        for start, length in sorted(blocks):
            if start < end+16 or start+length > size or (start | length) & 3:
                raise ValueError(f'Invalid free block at {tick}')
            end = start+length
        for start, length in blocks:
            end = start+length
            aligned = start + (-(offset+start) % 4096)
            openings.append((max(0, end-aligned), start, end))
        yield tick, openings
    if pos != len(data):
        raise ValueError('Unexpected trailing heap snapshots')


def native_opening(blocks):
    # ExpHeap chooses the largest raw payload that can fit four aligned bytes.
    # max retains the first block in list order on a tie.
    return max((b for b in blocks if b[0] >= 4), key=lambda b: b[2]-b[1],
               default=(0, 0, 0))[0]


def verify_openings(path, rows, expected):
    for tick, blocks in read_openings(path):
        if native_opening(blocks) != rows[tick][51]:
            raise ValueError(f'{path} native opening mismatch at {tick}')
        if tick in expected:
            total = sum(end-start for _, start, end in blocks)
            if (total, max(blocks)) != expected[tick]:
                raise ValueError(f'{path} changed fragmentation at {tick}')


# Each trial uses four 208 KiB walks at its base and four 204 KiB walks at base+2.
HEAP_TRACES = {
    4872, 4876, 4880, 4908, 4916, 4920, 4940, 4944, 4948, 4972, 4976, 4984,
    4988, 5000, 5004, 5012, 5016, 5032, 5036, 5040, 5048, 5064, 5080, 5084, 5096,
    5112, 5116, 5120, 5124, 5132, 5144, 5148, 5152, 5216, 5224, 5228, 5272, 5288,
    5304, 5336, 5344, 5368, 5384, 5392, 5400, 5408, 5416, 5432, 5448, 5464, 5480,
}
BANK_TRACES = HEAP_TRACES | {4840, 4844, 4852}
EXTRA_PAGE = BANK_TRACES | {4568, 4600, 4640, 4656, 4712, 4744, 4776, 4792, 4808, 4812, 4820}
OVERFLOW = BANK_TRACES | {4504, 4520, 4536, 4552, 4744, 4792, 4808, 4812, 4816, 4820}


def near_gaps(rows, outer, inner, inner_clear):
    """Return missing matrix updates per record, ignoring obstructed table pairs."""
    missing = {}
    for row in rows:
        tick = row[3]
        z = int(point(row, 5)[2]//32)
        drawn = mask(row, 19)
        if tick < 4200:
            drawn |= 3 << outer
        if tick < inner_clear:
            drawn |= 3 << inner
        # Each row holds four records. Table lamps sit one tile farther south.
        for k in range(48):
            distance = abs(z - (21 + 2*(k//4) + (k % 8 == 3)))
            if distance <= 3 and not drawn & (1 << k):
                missing.setdefault(k, []).append(tick)
    return missing


def changed_requests(rows):
    """Compare the requested record before and after freeing a full slot."""
    changes = []
    for i in range(2520, len(rows)-1):
        before, after = rows[i][56], rows[i+1][56]
        # High bits mark a pressure retirement. Status 8 is a full registry.
        if before >> 30 != 3 or before & 255 != 8 or not after:
            continue
        old, new = (before >> 8) & 255, (after >> 8) & 255
        if old != new:
            changes.append((i, old, new))
    return changes


def visitor_checks(rows):
    # The counter tracks queued footprint checks, not every actor query.
    for previous, current in zip(rows, rows[1:]):
        if current[31] - previous[31] not in (0, 1):
            raise ValueError(f'Unexpected visitor check count at {current[3]}')
    return rows[-1][31] - rows[0][31]


def measure(root, run, bits):
    label = ('UVYZ' if run % 4 else 'ABCD')[bits]
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    base = run - run % 4
    extra = 5 if base == 4816 else 4 if base in EXTRA_PAGE else 0
    if base in (5344, 5416) and bits == 2:
        label = 'U' if run % 4 else 'A'  # Separate profiles replayed the Y seed.
    if base == 5448 and bits == 3:
        label = 'V' if run % 4 else 'B'  # Same Z seed, staggered clearance.
    interrupted = base == 5224 and label in 'CDVY'
    rows, links, _, seen = read_tables(root, run, bits, label, 760+extra, secondary, pressure,
                                      missed_stops=(6690,) if interrupted else ())
    if interrupted:
        stopped = {'C': 1378, 'D': 720, 'V': 1334, 'Y': 833}
        if any(round(point(r, 5)[2]) != stopped[label] for r in rows[6690:]):
            raise ValueError(f'R{run} {label} changed interruption')
    if base in (5112, 5116):
        counts = ((1320, 1145, 1121, 1217)*2 if base == 5112 else
                  (4170, 1651, 1692, 1871, 1850, 1651, 1692, 1871))
        if visitor_checks(rows) != counts['ABCDUVYZ'.index(label)]:
            raise ValueError(f'R{run} {label} visitor check count changed')
    # R5112 through R5226 recorded the cleared word. R5228 captures
    # it before the test driver replaces inputs.
    if base in HEAP_TRACES and base >= 4908 and any(r[16] for r in rows):
        raise ValueError(f'R{run} {label} unexpected button word')
    if base in (4940, 4944) and bits in (0, 2):
        # With the southern tie change the TV arrives after its neighbors.
        early = [i for i in range(1, 60)
                 if mask(rows[i], 10) & ~mask(rows[i-1], 10)]
        order = [(mask(rows[i], 10) & ~mask(rows[i-1], 10)).bit_length()-1
                 for i in early[-4:]]
        if order != [20, 22, 23, 21]:
            raise ValueError(f'R{run} {label} southern preload changed')
        if bits == 2:
            missing = [r[3] for r in rows[4620:]
                       if abs(int(point(r, 5)[2]//32)-22) <= 3 and not mask(r, 19) & 8]
            if missing != list(range(6537, 6544)):
                raise ValueError(f'R{run} {label} return tabletop timing changed')
    snow_losses = {(5126, 'U'): [(5266, 45, 10), (6085, 37, 9)],
                   (5150, 'V'): [(5688, 46, 30)]}
    if (run, label) in snow_losses and tv_losses(rows) != snow_losses[run, label]:
        raise ValueError(f'R{run} {label} changed TV interruption with snowball')
    if base in (5464, 5480):
        verify_tv_source(rows, programme=(14,))
    if base == 5400:
        verify_tv_source(rows, handoff={'C': 2806, 'Y': 2679}[label], programme=(255, 14))
    if base == 5392:
        verify_tv_source(rows, programme=(255,))
    if base == 5384:
        # Different running clock. Require the precise, uninterrupted
        # source swap and both 601-update timelines in each trace.
        switches = (3744, 3618, 3712, 3879, 3889, 3813, 3630, 3738)
        verify_tv_source(rows, handoff=switches['ABCDUVYZ'.index(label)])
    if base in (5272, 5288, 5304, 5336, 5344, 5368):
        verify_tv_source(rows)
    if base == 5304:
        compare_masked_input(root, rows, label, run-24, bits)
        gaps = {10: [4200, 4201, 4202]}
        if label == 'Y':
            gaps[11] = [4820, 4821, 4822]
        if near_gaps(rows[2520:], 10, 18, 4200) != gaps:
            raise ValueError(f'R{run} {label} camera trial timing')
    if base in (5124, 5148, 5216, 5272) and bits == 2:
        delay = 6 if label == 'C' else 9
        expected = {10: [4200, 4201, 4202], 11: list(range(4820, 4820+delay))}
        if near_gaps(rows[2520:], 10, 18, 4200) != expected:
            raise ValueError(f'R{run} {label} changed southbound lamp timing')
    if base in (4920, 4948, 5016, 5064, 5084, 5096):
        if rows[6690][12].bit_count() != 32:
            raise ValueError(f'R{run} {label} incomplete final stop')
        if base == 4948 and bits == 2:
            missing = [r[3] for r in rows[4620:]
                       if abs(int(point(r, 5)[2]//32)-26) <= 3 and not mask(r, 19) & (1 << 11)]
            if missing != list(range(5659, 5666)):
                raise ValueError(f'R{run} {label} tabletop delay changed')
    if base in (4920, 4948):
        changes = changed_requests(rows)
        totals = (6, 3, 1, 0) if base == 4920 else (0, 4, 2, 0)
        if len(changes) != totals[bits]:
            raise ValueError(f'R{run} {label} unexpected request changes')
        if base == 4948 and bits == 2 and changes != [(4839, 1, 0), (5641, 9, 8)]:
            raise ValueError(f'R{run} {label} changed northbound replacement')
    if base in (4976, 4984, 5016):
        if changed_requests(rows):
            raise ValueError(f'R{run} {label} changed a full replacement request')
        if base == 4976 and bits == 2:
            missing = [r[3] for r in rows[4620:]
                       if abs(int(point(r, 5)[2]//32)-22) <= 3 and not mask(r, 19) & 8]
            if missing != list(range(6537, 6542)):
                raise ValueError(f'R{run} {label} final lamp timing changed')
    if (run, label) in ((4976, 'C'), (4978, 'Y'), (5000, 'C'), (5006, 'Y')):
        expected_count = 30 if base == 4976 else 27
        if any(rows[t][12].bit_count() != expected_count for t in (6690, 6719)):
            raise ValueError(f'R{run} {label} changed end-of-walk regression')
    if base in (5032, 5036):
        if changed_requests(rows) or any(rows[t][12].bit_count() != 32 for t in range(5010, 6720, 420)):
            raise ValueError(f'R{run} {label} replacement or stop changed')
        if bits == 2:
            for tick in (5667, 6508):
                r = rows[tick]
                if ((r[56] & 65535) != 7 << 8 or not r[49] or r[60] & 2
                        or (mask(r, 10) & ~mask(rows[tick-1], 10)) != 1 << 7):
                    raise ValueError(f'R{run} {label} lamp routing at {tick}')
    if base in BANK_TRACES:
        verify_bank_route(rows)
    if base in HEAP_TRACES:
        expected = {}
        if run in (4872, 4874):
            if bits == 0:
                expected = {5269: (331220, (84696, 694328, 782336)),
                            5270: (353760, (84696, 694328, 782336)),
                            5271: (352444, (96272, 438736, 535864))}
            elif bits == 2:
                expected = {4409: (474060, (77100, 311496, 389716)),
                            4410: (492876, (95916, 311496, 408532)),
                            4411: (494652, (118440, 311496, 431056))}
        verify_openings(root/f'azdense{label}/user/sdmc/Vapecord/Hp{run}.bin', rows, expected)
    if run in (4840, 4842) and bits in (0, 2):
        start, openings = ((5267, [84696]*4 + [96272]) if bits == 0 else
                           (4408, [77100, 77100, 95916, 118440]))
        if [r[51] for r in rows[start:start+len(openings)]] != openings:
            raise ValueError(f'{label} changed primary opening around TV release')
    if base in (4744, 4808, 4816, 4820, 4840, 4852, 4872, 4876):
        expected = {0: [(5269, 46, 8)], 2: [(4410, 39, 12)]}
        if run in (4852, 4854):
            expected = {0: [(5270, 46, 7)], 2: [(4411, 39, 12)]}
        if tv_losses(rows) != expected.get(bits, []):
            raise ValueError(f'{label} changed TV eviction or restoration')
    if run >= 4568:
        opening = 1177052 if run < 4600 else 1181148
        # The 765 KiB diagnostic reported the same largest opening as 764 KiB.
        reserve = 398812 if extra == 5 else opening - (760+extra)*1024
        if any(r[54] != reserve or r[44] != opening for r in rows[110:]):
            raise ValueError(f'{label} structure reserve changed')
    outer, inner = (34, 26) if bits < 2 else (10, 18)
    staggered = (run-4600) % 32 >= 16 if run >= 4600 else run in (
        4120, 4122, 4392, 4394, 4520, 4522, 4552, 4554)
    end = 4620 if staggered else 4200
    if (base in (5016, 5032, 5036, 5048, 5064, 5084, 5096, 5112, 5116)
            and (run, label) != (5116, 'A')):
        expected = {}
        if bits == 2:
            expected[10] = [4200, 4201, 4202]
            if base in (5064, 5096):
                # Load the table and its lamp together in the secondary pool.
                for tick, record in ((4310, 34), (4313, 35)):
                    r = rows[tick]
                    added = mask(r, 10) & ~mask(rows[tick-1], 10)
                    if added != 1 << record or not r[49] or r[60] & 2:
                        raise ValueError(f'R{run} {label} changed pair routing at {tick}')
            elif staggered:
                expected[39] = list(range(4399, 4412))
            else:
                expected[11] = list(range(4820, 4828 if label == 'C' else 4829))
        if near_gaps(rows[2520:], outer, inner, end) != expected:
            raise ValueError(f'R{run} {label} changed nearby gap timing')
    snow = SNOW.get((run, label))
    if snow is not None:
        first_live = next((r[3] for r in rows if mask(r, 10) & (1 << snow)), None)
        restored = SNOW_RETURN.get((run, label))
        if first_live != restored or not any(r[61] == 257+snow for r in rows):
            raise ValueError(f'{label} additional snowball mismatch')
    if (run, label) == (5122, 'U'):
        if ([r[3] for r in rows if r[61] == 515] != [5]
                or next((r[3] for r in rows if mask(r, 10) & 4), None) != 8):
            raise ValueError('Changed early visitor at record 2')
    # R5040 C cleared its snowball before both visitors were queued.
    concurrent_snow = int(snow is not None and (run, label) != (5040, 'C'))
    if (run, label) == (5116, 'A'):
        concurrent_snow = 2
        if any(mask(r, 10) & ((1 << 7) | (3 << 42)) for r in rows):
            raise ValueError('Unexpected actor on an obstructed footprint')
    if not links or max(r[63] for r in rows) != 2 + concurrent_snow:
        raise ValueError(f'{label} missing links or two concurrent deferrals')
    for record, slot, clear in ((outer, 57, 4200), (inner, 13, end)):
        centre = (1392, 32*(21+2*(record//4))+16)
        blocked = 3 << record
        for t, r in enumerate(rows):
            if point(r, slot)[:2] != (centre if t < clear else (0, 0)):
                raise ValueError(f'{label} incorrect test position at {t}')
            if t < clear and mask(r, 10) & blocked:
                raise ValueError(f'{label} visitor overlap at {t}')
        reason = 513+record
        if (run, label, record) == (4408, 'A', 26):
            reason = 283  # An additional snowball pre-empted the visitor.
        if not any(r[61] == reason for r in rows[:clear]):
            raise ValueError(f'{label} missing refusal for {record}')
    if base in OVERFLOW and any(
            (r[56] & 255) == 53 and r[59] >= 96000 for r in rows[110:]):
        raise ValueError(f'{label} refused a request despite a free spare')
    if any(r[50] < 128*1024 or r[54] < 384*1024 or not r[59] for r in rows[110:]):
        raise ValueError(f'{label} heap reserve')
    blocked = (3 << outer) | (3 << inner)
    ready = [next((r[3] for r in rows[t:] if mask(r, 25) & (3 << k) == 3 << k), None)
             for k, t in ((outer, 4200), (inner, end))]
    others = {r[61] for r in rows if r[61]} - {513+outer, 513+inner}
    phases = [phase(rows[110:420], blocked), phase(rows[420:710], blocked),
              phase(rows[2520:4200], blocked)]
    if end > 4200:
        phases.append(phase(rows[4200:end], 3 << inner))
    phases.append(phase(rows[end:]))
    print(run, label, ready, sorted(others), seen, max(r[63] for r in rows), *phases)
    return ready, others, seen, phases


def audit(root, first, expected=None):
    # Keep failures in the reference data. Never discard a run just
    # because the two requests eventually succeeded.
    walks = []
    for run in (first, first+2):
        for bits in range(4):
            label = ('UVYZ' if run % 4 else 'ABCD')[bits]
            if first in (5304, 5392, 5400) and bits != 2:
                continue  # Northbound camera experiment on C and Y only.
            if first == 5228 and label not in 'CDVY':
                continue  # Only the four interrupted walks were repeated.
            if (run, bits) == (4552, 2):
                # Exclude C from the totals. The player missed the first
                # stop and left column 41 for part of the return.
                path = root/'azdenseC/user/sdmc/Vapecord/Pa4552.bin'
                walk = [r for r in ROW.iter_unpack(path.read_bytes()) if 2520 <= r[3] < 6720]
                if (len(walk) != 4200 or round(point(walk[390], 5)[2]) != 1041
                        or sum(int(point(r, 5)[0]//32) != 41 for r in walk) != 418):
                    raise ValueError('Changed interrupted walk')
                continue
            if (run, bits) == (4990, 2):
                # Y was running the separate R5006 staggered retry.
                continue
            ready, others, seen, phases = measure(root, run, bits)
            snow = SNOW.get((run, label))
            if (run, label) == (5122, 'U'):
                if others != {515} or seen != 48 or None in ready:
                    raise ValueError('Changed early visitor recovery')
                continue
            if (run, label) == (5116, 'A'):
                if others != {264, 299} or seen != 45 or None in ready:
                    raise ValueError('Changed double snowball case')
                continue
            if snow is not None:
                expected_seen = 48 if (run, label) in SNOW_RETURN else 47
                if (run, label) in ((4940, 'B'), (5012, 'B')):
                    expected_seen = 46  # The table and its child stay absent.
                if others != {257+snow} or seen != expected_seen or None in ready:
                    raise ValueError(f'R{run} unexpected third obstruction')
                continue
            if others or seen != 48 or None in ready:
                raise ValueError(f'R{run} incomplete or obstructed trial')
            if first == 5224 and label in 'CDVY':
                continue  # Last stop missed. Validate above but exclude from totals.
            walks.append(phases[2:])
    for i, group in enumerate(zip(*walks, strict=True)):
        totals = (min(p[0] for p in group), *(sum(p[k] for p in group) for k in (1, 2, 3)))
        print(first, len(walks), i, totals)
        if expected is not None and totals != expected[i]:
            raise ValueError(f'R{first} changed streaming measurements {totals}')


def interrupted_returns(root):
    # The scripted stick input continued, but none of the eight residents
    # completed the route. Never count stationary samples as good walks.
    for j, label in enumerate('ABCDUVYZ'):
        run = 4656 + 2*(j//4)
        seed = root/('tables2926'+'UVYZ'[j % 4])
        verify_recovery(root, run, label, seed, *tables(root, j % 4))
        path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
        walk = [r for r in ROW.iter_unpack(path.read_bytes()) if 2520 <= r[3] < 6720]
        positions = {r[5:8] for r in walk[390::420]}
        if (len(walk) != 4200 or len(positions) != 1
                or not all(any(r[4] == direction for r in walk)
                           for direction in (0x40000000, 0x80000000))):
            raise ValueError(f'R{run} {label} interruption changed')


def interrupted_start(root):
    # Raw Start was already present before scripted input. These traces
    # measure the interruption only, never normal walking performance.
    for j, label in enumerate('ABCDUVYZ'):
        run = 4884 + 2*(j//4)
        seed = root/('tables2926'+'UVYZ'[j % 4])
        verify_recovery(root, run, label, seed, *tables(root, j % 4))
        folder = root/f'azdense{label}/user/sdmc/Vapecord'
        rows = [r for r in ROW.iter_unpack((folder/f'Pa{run}.bin').read_bytes()) if r[3] < 6720]
        if [r[3] for r in rows] != list(range(6720)):
            raise ValueError(f'R{run} {label} incomplete input trace')
        start = next((r[3] for r in rows if r[16] & 8), None)
        if (start != (2554, 2583, 2598, 2568, 3232, 2418, 3285, 2873)[j]
                or any(r[4] & 8 for r in rows)
                or len({r[5:8] for r in rows[3330::420]}) != 1):
            raise ValueError(f'R{run} {label} Start interruption changed')
        verify_openings(folder/f'Hp{run}.bin', rows, {})


def matched_crossings(root, candidate):
    # The controller reverses at a position threshold. Compare only
    # complete legs with bit-identical XYZ samples across both builds.
    results = [[], []]
    for j, label in enumerate('ABCDUVYZ'):
        blocked = (3 << 34 | 3 << 26) if j % 4 < 2 else (3 << 10 | 3 << 18)
        positions = []
        for index, base in enumerate((4672, candidate)):
            run = base + 2*(j//4)
            path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = [r for r in ROW.iter_unpack(path.read_bytes()) if 2520 <= r[3] < 5460]
            positions.append([r[5:8] for r in rows])
            results[index].extend((phase(rows[:1680], blocked), phase(rows[1680:])))
        if len(positions[0]) != 2940 or positions[0] != positions[1]:
            raise ValueError(f'{label} unmatched player path')
    for phases, expected in zip(results, [(16, 152, 232, 20), (20, 23, 131, 0)]):
        actual = (min(p[0] for p in phases), *(sum(p[k] for p in phases) for k in (1, 2, 3)))
        if actual != expected:
            raise ValueError(f'Changed matched crossing measurements {actual}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    audit(args.root, 4104, [(20, 0, 134, 0), (16, 192, 159, 40)])
    for first in (4120, 4392, 4688):
        audit(args.root, first, [(20, 0, 134, 0), (17, 35, 87, 20), (15, 205, 102, 0)])

    audit(args.root, 4376, [(20, 0, 151, 7), (16, 207, 191, 40)])
    # The broader tie rule was rejected. Retain the adverse comparison.
    for run in (4408, 4410):
        for bits in range(4):
            ready, others, seen, phases = measure(args.root, run, bits)
            if run == 4408 and bits == 0:
                if others != {283} or ready[1] is not None:
                    raise ValueError('Expected persistent snowball on inner table')
            elif others or seen != 48 or None in ready:
                raise ValueError('Incomplete experimental route')
            elif bits == 3 and phases[-1] != (13, 25, 31, 22):
                raise ValueError('Changed D/Z clearance regression')

    audit(args.root, 4440, [(16, 60, 350, 110), (25, 6, 14, 0)])
    audit(args.root, 4472, [(17, 61, 177, 42), (16, 192, 173, 40)])
    audit(args.root, 4504, [(20, 6, 112, 0), (16, 112, 98, 16)])
    audit(args.root, 4520, [(21, 0, 121, 0), (17, 23, 57, 20), (18, 108, 54, 0)])
    audit(args.root, 4536, [(20, 0, 280, 18), (14, 266, 366, 77)])
    audit(args.root, 4552, [(20, 1, 185, 9), (14, 87, 131, 196), (13, 193, 321, 209)])
    audit(args.root, 4568, [(20, 0, 53, 0), (20, 23, 62, 0)])
    for first in (4600, 4640):
        audit(args.root, first, [(20, 0, 66, 0), (20, 23, 74, 0)])
    audit(args.root, 4672, [(20, 0, 134, 0), (16, 192, 159, 40)])
    matched_crossings(args.root, 4640)
    interrupted_returns(args.root)
    interrupted_start(args.root)
    audit(args.root, 4712, [(20, 0, 66, 0), (16, 32, 60, 24), (12, 308, 233, 728)])
    audit(args.root, 4744, [(21, 0, 66, 0), (16, 32, 60, 24), (21, 0, 58, 16)])
    audit(args.root, 4776, [(20, 0, 66, 0), (16, 32, 60, 24), (13, 468, 254, 758)])
    audit(args.root, 4792, [(21, 0, 66, 0), (20, 23, 74, 0)])
    matched_crossings(args.root, 4792)
    for first in (4808, 4816, 4820, 4840, 4872, 4876):
        audit(args.root, first, [(21, 0, 66, 0), (16, 32, 60, 24), (21, 0, 58, 16)])
    audit(args.root, 4812, [(21, 0, 66, 0), (13, 154, 72, 0), (11, 360, 128, 22)])
    audit(args.root, 4844, [(16, 26, 214, 22), (16, 38, 120, 18), (11, 370, 430, 519)])
    audit(args.root, 4852, [(21, 0, 66, 0), (15, 34, 62, 24), (21, 0, 58, 14)])
    audit(args.root, 4880, [(23, 0, 63, 0), (21, 10, 27, 8), (18, 30, 138, 33)])
    audit(args.root, 4908, [(18, 16, 40, 25), (16, 38, 51, 0), (16, 105, 174, 41)])
    audit(args.root, 4916, [(18, 16, 60, 25), (16, 38, 51, 0), (16, 102, 193, 35)])
    audit(args.root, 4940, [(22, 0, 49, 0), (16, 32, 49, 0), (20, 14, 44, 0)])
    audit(args.root, 4944, [(22, 0, 62, 0), (16, 32, 60, 0), (20, 14, 44, 0)])
    audit(args.root, 4948, [(22, 0, 62, 0), (16, 32, 60, 0), (20, 14, 58, 0)])
    audit(args.root, 4920, [(22, 0, 62, 0), (20, 23, 74, 0)])
    audit(args.root, 4972, [(22, 0, 62, 0), (16, 32, 60, 0), (14, 290, 255, 59)])
    audit(args.root, 4976, [(22, 0, 62, 0), (16, 32, 60, 0), (20, 10, 40, 0)])
    audit(args.root, 4984, [(22, 0, 62, 0), (20, 23, 74, 0)])
    audit(args.root, 4988, [(22, 0, 62, 0), (21, 11, 38, 0)])
    audit(args.root, 5000, [(22, 0, 62, 0), (16, 16, 41, 0), (20, 0, 46, 0)])
    ready, others, seen, phases = measure(args.root, 5006, 2)
    if others or seen != 48 or None in ready or phases[2:] != [
            (28, 0, 0, 0), (16, 16, 19, 0), (26, 0, 22, 0)]:
        raise ValueError('R5006 retry changed')
    audit(args.root, 5012, [(22, 0, 49, 0), (16, 32, 49, 0), (14, 68, 56, 34)])
    audit(args.root, 5016, [(22, 0, 62, 0), (20, 23, 74, 0)])
    for first in (5032, 5036):
        audit(args.root, first, [(22, 0, 62, 0), (16, 32, 60, 0), (20, 0, 24, 0)])
    audit(args.root, 5040, [(18, 12, 148, 0), (26, 3, 24, 0), (13, 168, 161, 0)])
    audit(args.root, 5048, [(22, 0, 62, 0), (20, 23, 74, 0)])
    for first in (5064, 5096):
        audit(args.root, first, [(22, 0, 64, 0), (24, 6, 35, 0), (21, 0, 25, 0)])
    audit(args.root, 5080, [(22, 0, 62, 0), (19, 30, 87, 0)])
    audit(args.root, 5084, [(22, 0, 64, 0), (20, 23, 74, 0)])
    audit(args.root, 5112, [(22, 0, 64, 0), (20, 23, 74, 0)])
    audit(args.root, 5116, [(22, 0, 54, 0), (20, 23, 74, 0)])
    audit(args.root, 5120, [(22, 0, 54, 0), (19, 38, 147, 348)])
    audit(args.root, 5124, [(22, 0, 54, 0), (20, 21, 67, 0)])
    audit(args.root, 5132, [(22, 0, 64, 0), (24, 6, 35, 0), (21, 0, 25, 0)])
    ready, others, seen, phases = measure(args.root, 5146, 0)
    if others or seen != 48 or None in ready or phases[2:] != [(22, 0, 10, 0), (30, 0, 0, 0)]:
        raise ValueError('R5146 retry changed')
    audit(args.root, 5148, [(22, 0, 50, 0), (20, 21, 55, 0)])
    ready, others, seen, phases = measure(args.root, 5154, 1)
    if others or seen != 48 or None in ready or phases[2:] != [(26, 0, 14, 0), (24, 0, 12, 0)]:
        raise ValueError('R5154 retry changed')
    audit(args.root, 5216, [(22, 0, 64, 0), (20, 21, 72, 0)])
    audit(args.root, 5224, [(22, 0, 42, 0), (24, 0, 11, 0), (30, 0, 0, 0)])
    audit(args.root, 5228, [(23, 0, 22, 0), (24, 6, 24, 0), (21, 0, 25, 0)])
    audit(args.root, 5272, [(22, 0, 64, 0), (20, 21, 67, 0)])
    audit(args.root, 5288, [(22, 0, 64, 0), (24, 6, 35, 0), (21, 0, 25, 0)])
    audit(args.root, 5304, [(28, 0, 0, 0), (20, 9, 41, 0)])
    audit(args.root, 5336, [(22, 0, 64, 0), (20, 6, 62, 0)])
    audit(args.root, 5368, [(22, 0, 64, 0), (20, 6, 62, 0)])
    audit(args.root, 5384, [(22, 0, 64, 0), (24, 6, 35, 0), (21, 0, 25, 0)])
    audit(args.root, 5392, [(28, 0, 0, 0), (25, 6, 13, 0), (21, 0, 25, 0)])
    audit(args.root, 5400, [(28, 0, 0, 0), (20, 6, 40, 0)])
    audit(args.root, 5464, [(22, 0, 64, 0), (20, 6, 52, 0)])
    audit(args.root, 5480, [(22, 0, 64, 0), (24, 6, 35, 0), (21, 0, 25, 0)])
