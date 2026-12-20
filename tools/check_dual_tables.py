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
        (4522, 'V'): 18, (4570, 'V'): 15}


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
        blocks = sorted(struct.iter_unpack('<2I', data[pos:pos+8*count]))
        pos += 8*count
        end = 152
        openings = []
        for start, length in blocks:
            if start < end+16 or start+length > size:
                raise ValueError(f'Invalid free block at {tick}')
            end = start+length
            aligned = start + (-(offset+start) % 4096)
            openings.append((max(0, end-aligned), start, end))
        yield tick, sorted(openings, reverse=True)
    if pos != len(data):
        raise ValueError('Unexpected trailing heap snapshots')


def verify_openings(path, rows, expected):
    for tick, blocks in read_openings(path):
        if not blocks or blocks[0][0] != rows[tick][51]:
            raise ValueError(f'{path} native opening mismatch at {tick}')
        if tick in expected:
            total = sum(end-start for _, start, end in blocks)
            if (total, blocks[0]) != expected[tick]:
                raise ValueError(f'{path} changed fragmentation at {tick}')


# Each trial uses four 208 KiB walks at its base and four 204 KiB walks at base+2.
HEAP_TRACES = {4872, 4876, 4880}
BANK_TRACES = HEAP_TRACES | {4840, 4844, 4852}
EXTRA_PAGE = BANK_TRACES | {4568, 4600, 4640, 4656, 4712, 4744, 4776, 4792, 4808, 4812, 4820}
OVERFLOW = BANK_TRACES | {4504, 4520, 4536, 4552, 4744, 4792, 4808, 4812, 4816, 4820}


def measure(root, run, bits):
    label = ('UVYZ' if run % 4 else 'ABCD')[bits]
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    base = run - run % 4
    extra = 5 if base == 4816 else 4 if base in EXTRA_PAGE else 0
    rows, links, _, seen = read_tables(root, run, bits, label, 760+extra, secondary, pressure)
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
    snow = SNOW.get((run, label))
    if snow is not None:
        first_live = next((r[3] for r in rows if mask(r, 10) & (1 << snow)), None)
        restored = {(4522, 'V'): 2764, (4570, 'V'): 4519}.get((run, label))
        if first_live != restored or not any(r[61] == 257+snow for r in rows):
            raise ValueError(f'{label} additional snowball mismatch')
    if not links or max(r[63] for r in rows) != 2 + (snow is not None):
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
            if (run, bits) == (4552, 2):
                # Exclude C from the totals. The player missed the first
                # stop and left column 41 for part of the return.
                path = root/'azdenseC/user/sdmc/Vapecord/Pa4552.bin'
                walk = [r for r in ROW.iter_unpack(path.read_bytes()) if 2520 <= r[3] < 6720]
                if (len(walk) != 4200 or round(point(walk[390], 5)[2]) != 1041
                        or sum(int(point(r, 5)[0]//32) != 41 for r in walk) != 418):
                    raise ValueError('Changed interrupted walk')
                continue
            ready, others, seen, phases = measure(root, run, bits)
            label = ('UVYZ' if run % 4 else 'ABCD')[bits]
            snow = SNOW.get((run, label))
            if snow is not None:
                if others != {257+snow} or seen != (48 if snow in (18, 15) else 47) or None in ready:
                    raise ValueError(f'R{run} unexpected third obstruction')
                continue
            if others or seen != 48 or None in ready:
                raise ValueError(f'R{run} incomplete or obstructed trial')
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
