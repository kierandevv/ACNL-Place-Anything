"""Compare EUR WA field entry and collision counts with identical saved layouts."""
from collections import Counter
from pathlib import Path
import struct
import sys

from check_cluster_walk import ROW, check_buildings, check_town, inventories, layout_files, pos
from check_snow_route import path

LABS = 'ABCDUVYZ'
ORDER = (LABS, 'CDABYZUV', 'UVYZABCD', 'YZUVCDAB')
COLUMNS = (49, 51, 53, 55, 57)


def collision_sample(row, previous):
    live = row[6] | row[8] << 32
    drawn = row[10] | row[11] << 32
    if drawn & ~live or live.bit_count() != row[9].bit_count():
        raise ValueError('Unexpected actor count')
    # A newly reserved slot can wait for its first matrix. A retirement
    # still contributes on the update where its slot leaves the registry.
    if row[53] != 7 + drawn.bit_count() + (previous & ~live).bit_count():
        raise ValueError('Collision count disagrees with matrices and retirements')
    return live


def inspect(rows, mode):
    # Only the first 2,400 requests carry the five collision headers.
    if len(rows) != 2400 or any(r[:2] != (mode, t) for t, r in enumerate(rows)):
        raise ValueError('Incomplete or mislabelled entry')
    peaks = tuple(max(r[c] for r in rows) for c in COLUMNS)
    if max(peaks) > 100:
        raise ValueError('Collision count above native list capacity')
    field = [r for r in rows if r[3] != 0xffffffff]
    near = bool(mode & 2)
    start = (1600, 912) if near else (2096, 2144)
    active = near and mode < 4
    if len(field) < 900 or any(r[2:4] != (0, t) or pos(r) != start or r[4] or r[60] >> 31
                               for t, r in enumerate(field)):
        raise ValueError('Incomplete or disturbed field observation')
    mask = 0
    for t, r in enumerate(field):
        mask = collision_sample(r, mask)
        if not active and mask:
            raise ValueError('Unexpected actor count')
        if t >= 100 and (r[9] != (0xffffffff if active else 0) or
                         r[53] != 7 + r[9].bit_count()):
            raise ValueError('Unexpected settled collision count')
    return peaks


def crossing(rows, mode, all_active=False, expected_misses=()):
    if len(rows) != 6000 or any(r[:2] != (mode, i) for i, r in enumerate(rows)):
        raise ValueError('Incomplete crossing trace')
    if any(r[c] > 100 for r in rows for c in COLUMNS):
        raise ValueError('Collision count above native list capacity')
    field = [r for r in rows if r[3] != 0xffffffff]
    if len(field) < 4200 or pos(field[0]) != (1600, 912):
        raise ValueError('Incomplete corridor approach')
    active = all_active or mode < 4
    misses = []
    delays = []
    pending = {}
    mask = 0
    for t, r in enumerate(field):
        if r[2:4] != (0, t) or r[60] >> 31:
            raise ValueError('Missing update or actor mismatch')
        x, _ = pos(r)
        leg, tick = divmod(t, 420)
        direction = 1 if leg % 2 else -1
        moving = leg < 10 and 70 <= tick < 310 and (x < 1590 if direction == 1 else x > 874)
        if r[4] != ((1 if direction == 1 else 2) << 28 if moving else 0):
            raise ValueError('Stick mismatch')
        if leg < 10 and tick == 390 and (x < 1580 if direction == 1 else x > 900):
            misses.append(leg)
        if not active and r[9]:
            raise ValueError('Furniture in empty control')
        previous = mask
        mask = collision_sample(r, previous)
        new = mask & ~previous
        while new:
            bit = new & -new
            pending[bit] = t
            new ^= bit
        drawn = r[10] | r[11] << 32
        for bit, start in list(pending.items()):
            if not mask & bit:
                raise ValueError('Retired before first matrix')
            if drawn & bit:
                delays.append((field[start][1], t-start))
                del pending[bit]
    if tuple(misses) != expected_misses:
        raise ValueError(f'Unexpected missed endpoints {misses}')
    if pending:
        raise ValueError('Unfinished matrix observation')
    peak = max(r[9].bit_count() for r in field)
    if peak != (32 if active else 0):
        raise ValueError('Unexpected crossing peak')
    return peak, delays


COMPACT = struct.Struct('<20I')


def expand(sample):
    row = [0]*64
    row[:12] = sample[:12]
    row[49:58:2] = sample[12:17]
    row[60], row[61], row[63] = sample[17:]
    return tuple(row)


def buffered(post, mode, build=2550):
    data = (post/f'Memory{build}.bin').read_bytes()
    if len(data) != 6000 * COMPACT.size:
        raise ValueError('Partial memory capture')
    rows = [expand(sample) for sample in COMPACT.iter_unpack(data)]
    full = post/f'Pa{build}.bin'
    if mode < 4:
        original = list(ROW.iter_unpack(full.read_bytes()))
        columns = (*range(12), *COLUMNS, 60, 61, 63)
        if len(original) != len(rows) or any(a[k] != b[k] for a, b in zip(original, rows)
                                             for k in columns):
            raise ValueError('Periodic and memory traces disagree')
    elif full.exists():
        raise ValueError('Periodic trace in memory-only test')
    return rows


def verify(root):
    seed = root/'open2269C'
    inventory = inventories((seed/'garden_plus.dat').read_bytes())
    layouts = layout_files(seed)
    swap = 'UVYZABCD'
    orders = (*ORDER, LABS, swap, LABS, LABS, LABS, swap, LABS, swap, LABS)
    reference = None
    for run, order in enumerate(orders, 2540):
        for lab in LABS:
            post = root/f'mount{run}{lab}/post'
            trace = post/f'Pa{run}.bin' if run in (2540, 2544, 2548) else path(root, run, lab, 'Pa')
            log = (root/f'wall{run}{lab}.log').read_bytes()
            if b'unmapped' in log.lower() or b'ModuleFtr' not in log:
                raise ValueError(f'Check emulator log R{run} {lab}')
            models = {line.split(b'in use for ')[-1] for line in log.splitlines()
                      if b'in use for /Strc/' in line}
            if len(models) != (0 if run >= 2547 else 318):
                raise ValueError('Unexpected building replacement count')
            data = (post/'garden_plus.dat').read_bytes()
            check_town(data)
            check_buildings(data)
            if inventories(data) != inventory or layout_files(post) != layouts:
                raise ValueError(f'Unexpected saved state R{run} {lab}')
            mode = order.index(lab)
            if run >= 2550:
                rows = buffered(post, mode, 2552 if run == 2552 else 2550)
            else:
                with trace.open('rb') as f:
                    rows = list(ROW.iter_unpack(f.read() if run >= 2544 else f.read(2400 * ROW.size)))
            if run < 2544:
                print(run, lab, mode, *inspect(rows, mode))
                continue
            slow = (run == 2550 and lab == 'U') or (run == 2552 and mode % 4 < 2)
            peak, delays = crossing(rows, mode, run >= 2548, (0,) if slow else ())
            if slow:
                route = [pos(r) for r in rows if r[3] != 0xffffffff][:420]
                if run == 2550:
                    reference = route
                elif lab in 'BU' and route != reference:
                    raise ValueError('Controlled snowball path changed')
            if run >= 2550 and mode >= 4 and any(wait != 1 for _, wait in delays):
                raise ValueError('Unexpected first matrix delay without periodic writes')
            period = 30 if 2548 <= run <= 2549 and mode >= 4 else 20
            aligned = sum(tick % period == 0 and wait > 1 for tick, wait in delays)
            if run >= 2550 and mode >= 4:
                period = 0
            counts = Counter(wait for _, wait in delays)
            print(run, lab, mode, peak, aligned, period, dict(sorted(counts.items())),
                  'missed first endpoint' if slow else 'all endpoints')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
