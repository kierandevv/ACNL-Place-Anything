"""Compare the same three crossings before and after native Save and Continue."""
import csv
from itertools import groupby
from pathlib import Path
import sys

from check_fallback_saves import (KEY, PREFIX, ROW, check_files, check_route,
                                  decode, devices_match, distance, expected, pos)
from check_stream_reuse import eviction_runs


def reached(row, east, records):
    x, _ = pos(row)
    if not (x > 1580 if east else x < 900):
        return False
    mask = row[6] | row[8] << 32
    ready = row[12] | row[13] << 32
    available = sum(1 << i for i in records)
    required = (0xf0f0e739cfff if east else 0x0f0f18c63335) & available
    # Picking up the eastern cushion frees one slot. Several equally
    # distant records can take it. Keep all other expected pieces.
    count = 32 if east else required.bit_count()
    return (mask == ready and mask.bit_count() == count and not mask & ~available
            and mask & required == required and devices_match(row, required, records))


def measure(play, n, records, directional=False, pressure_window=None):
    if len(play) < 1260:
        raise ValueError('Incomplete return walk')
    play = play[:1260]
    check_route(play, records)
    stops = sum(reached(r, (i+n) % 2 == 0, records) for i, r in enumerate(play[390::420]))
    gaps = [0]*(6 if directional else 4)
    behind = removals = 0
    last = play[69][6] | play[69][8] << 32
    for row in play[70:]:
        x, z = pos(row)
        mask = row[10] | row[11] << 32
        live = row[6] | row[8] << 32
        removals += (last & ~live).bit_count()
        last = live
        ready = row[12] | row[13] << 32
        if (live.bit_count() != row[9].bit_count() or mask & ~live or ready & ~mask
                or sum(1 << (i-1) for i in row[16:48] if i) != live
                or any(live & (1 << i) and not live & (1 << ((i-4)//2))
                       for i in range(4, 12))):
            raise ValueError('Invalid active set or unparented device')
        for i, piece in records.items():
            d = distance(piece, int(x//32), int(z//32))
            if d < len(gaps) and not mask & (1 << i):
                gaps[d] += 1
                if d == 3 and directional:
                    east = (n + row[3]//420) % 2 == 0
                    behind += (piece[1]-int(x//32)) * (1 if east else -1) <= 0
    allocated = [r for r in play if r[15]]
    stage = min(r[63] for r in play[70:] if not pressure_window or r[3] not in pressure_window)
    if stage < 128*1024:
        raise ValueError('Stage headroom lost')
    if allocated and any(r[15] != allocated[0][15] for r in play[allocated[0][3]:]):
        raise ValueError('Pool changed size while live')
    return [stops, max(r[15] for r in play)//1024, stage,
            sum((r[62] & 255) == 53 for r in play), sum(eviction_runs(play)),
            min(r[9].bit_count() for r in play[70:]), *gaps] + (
                [behind, removals] if directional else [])


def check(root, run, n, lab, directional=False, *, routing_trial=False):
    files, inv, original, shelf = expected(root/f'open2269{lab}', n, True)
    saved = decode(files[f'{PREFIX}-1.bin'], KEY, 1)[1]
    check_files(root/f'mount{run}{lab}/post', files, inv)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
    if (len(rows) != 6000 or rooms != [94, 99, 0, 96, 0]
            or any(r[:2] != (n, i) for i, r in enumerate(rows))):
        raise ValueError('Invalid Save and Continue route')
    first, back = [[r for r in g if r[3] != 0xffffffff]
                   for room, g in groupby(rows, key=lambda r: r[2]) if room == 0]
    pressure = 128 if run in (2396, 2402, 2403, 2408, 2459) else 148
    if routing_trial or run in (2605, 2614):
        pressure = 176 if run == 2605 else 180
        if len(back) < 1260:
            raise ValueError('Missing Continue crossing')
    expanded_trial = 2692 <= run <= 2698 or run in (2702, 2703, 2704, 2705, 2711, 2712, 2713, 2714, 2716, 2717, 2718, 2719, 2720, 2724, 2728, 2732)
    # Some private builds sample an aligned opening in word 14 after allocation.
    if run == 2616 or expanded_trial:
        if any(r[14] != pressure*1024 for r in first[3:1260] if not r[15]):
            raise ValueError('Wrong initial allocation')
    elif any(r[14] != pressure*1024 for r in first[70:1260]):
        raise ValueError('Unexpected pressure fixture')
    if (any(r[3] != i or r[60] >> 31 for visit in (first, back) for i, r in enumerate(visit))
            or not devices_match(first[1410], 0xfff, original)
            or not devices_match(first[1550], 0xfff, saved)
            or first[1810][61] != 0x7ffe2d42 or first[1811][61] != 0x2d427ffe
            or any(shelf+1 in r[16:48] for r in back)):
        raise ValueError('Incorrect restoration or transfer')
    for visit, (play, records) in enumerate(((first, original), (back, saved))):
        window = range(400, 635) if run == 2614 or routing_trial else None
        if window:
            blocked = play[window.start:window.stop]
            if (not any(r[62] & 255 == 51 for r in blocked)
                    or any(not 0 < r[63] < 96*1024 or not r[60] & (1 << 15)
                           or r[62] >> 31 or (r[62] >> 30 and r[62] & 255 not in (8, 51))
                           for r in blocked)
                    or play[window.stop][60] & (1 << 15)):
                raise ValueError('Late allocation or retirement mismatch')
        metrics = measure(play, n, records, directional, window)
        if run in (2719, 2720, 2724, 2728, 2732):
            # The artificial shortage ends at 635. Check individual updates,
            # including the return leg, rather than only the stopped player.
            for row in play[70:1260]:
                t = row[3]
                radius = 2 if t < 400 or t >= 661 else 1 if t >= 648 else 0
                x, z = pos(row)
                drawn = row[10] | row[11] << 32
                for i, piece in records.items():
                    if not drawn & (1 << i) and distance(piece, int(x//32), int(z//32)) <= radius:
                        raise ValueError(f'Late model {lab} visit {visit} update {t} record {i}')
        if routing_trial:
            pool_kib = 204 if run == 2691 or expanded_trial else 216
            if (metrics[:2] != [3, pool_kib] or play[3][14] != 180*1024
                    or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower()):
                raise ValueError(f'Invalid routing trial {run} {lab}')
        elif window:
            # These later model refusals occurred after the temporary
            # stage allocation was released, with stage headroom restored.
            expected_counts = {('D', 0): [6, 6], ('D', 1): [17, 15], ('Z', 1): [9, 8]}
            if (metrics[:2] != [3, 216] or metrics[3:5] != expected_counts.get((lab, visit), [0, 0])
                    or any(r[62] & 255 == 53 for r in play[:window.stop])):
                raise ValueError(f'Late allocation recovery failed {lab} {metrics}')
        if run in (2407, 2408, 2458, 2459, 2605):
            stops, pool, stage, refusals, evictions, minimum, *gaps = metrics
            if (stops != 3 or pool != {128: 256, 148: 240, 176: 216}[pressure]
                    or refusals or evictions or any(gaps[:3])):
                raise ValueError(f'Crowded fallback regression R{run} {lab} visit {visit}')
        yield [run, lab, visit]+metrics


def check_disturbance(root, run, n, lab, missing):
    """Verify failed approaches separately. Never score them as clean crossings."""
    files, inv, original, shelf = expected(root/f'open2269{lab}', n, True)
    check_files(root/f'mount{run}{lab}/post', files, inv)
    raw = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(raw.read_bytes()))
    visits = [[r for r in g if r[3] != 0xffffffff]
              for room, g in groupby(rows, key=lambda r: r[2]) if room == 0]
    if (len(rows) != 6000 or len(visits) != 2 or any(len(q) < 1260 for q in visits)
            or any(r[:2] != (n, t) for t, r in enumerate(rows))
            or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower()):
        raise ValueError('Invalid disturbed run')
    for visit, play in enumerate(visits):
        seen = 0
        for r in play[:1260]:
            seen |= r[12] | r[13] << 32
        required = sum(1 << k for k in original if not visit or k != shelf)
        if missing is None:
            short = [t for t in (390, 1230) if pos(play[t])[0] >= 900]
            expected_short = [] if visit else [390, 1230] if run == 2622 else [390]
            if short != expected_short:
                raise ValueError('Expected short west approaches')
        elif not any(r[62] >> 8 & 255 == missing and r[60] & 255 for r in play[:1260]):
            raise ValueError('Missing queue evidence')
        if seen ^ required != (0 if missing is None else 1 << missing):
            raise ValueError('Unexpected record coverage')


def compare_positions(root, lab, run):
    def crossings(run):
        raw = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        return [(r[5], r[7]) for r in ROW.iter_unpack(raw.read_bytes()) if r[3] < 1260]
    control = crossings(2614)
    if len(control) != 2520 or control != crossings(run):
        raise ValueError(f'Different walking positions in {lab}')


def compare_routing(root, output):
    """Keep the two affected towns separate from the broader replay."""
    disturbed = {(2619, 'D'): 18, (2622, 'B'): None, (2622, 'V'): 39,
                 (2625, 'D'): None, (2626, 'B'): None}
    for run in (2614, *range(2616, 2627), 2628, 2632, 2633, 2634):
        labs = 'ABCDUVYZ'
        if 2616 <= run <= 2620:
            labs = 'DZ'
        elif run in (2623, 2633):
            labs = 'DVZ'
        for lab in labs:
            n = 'ABCDUVYZ'.index(lab)
            if (run, lab) in disturbed:
                check_disturbance(root, run, n, lab, disturbed[run, lab])
                print(f'Excluded disturbed approach R{run} {lab}', file=sys.stderr)
            else:
                visits = list(check(root, run, n, lab, routing_trial=True))
                if run in (2628, 2634):
                    compare_positions(root, lab, run)
                    counts = {('D', 1): [12, 11]}
                    if run == 2634:
                        counts.update({('D', 0): [6, 6], ('Z', 1): [9, 8]})
                    for row in visits:
                        if row[6:8] != counts.get((lab, row[2]), [0, 0]):
                            raise ValueError(f'Unexpected model pressure in {lab}')
                output.writerows(visits)
            if run in (2626, 2634):
                if (run, lab) == (2634, 'B'):
                    check_late_drop(root, n, lab)
                    print('Excluded R2635 B stage margin failure', file=sys.stderr)
                    output.writerow(cold(root, n, lab, save=run, restart=2637))
                else:
                    output.writerow(cold(root, n, lab, save=run))


def check_late_drop(root, n, lab):
    files, inv, _, shelf = expected(root/f'open2269{lab}', n, True)
    saved = decode(files[f'{PREFIX}-1.bin'], KEY, 1)[1]
    check_files(root/f'mount2635{lab}/post', files, inv)
    raw = root/f'azdense{lab}/user/sdmc/Vapecord/Pa2635.bin'
    rows = list(ROW.iter_unpack(raw.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != 3600 or len(play) < 1260 or play[1215][63] != 142496
            or play[1216][63] != 122016 or play[1216][62] or min(r[63] for r in play[70:]) != 122016
            or any(shelf+1 in r[16:48] for r in play)
            or any(not reached(play[t], (n+t//420) % 2 == 0, saved) for t in (390, 810, 1230))
            or b'unmapped' in (root/f'wall2635{lab}.log').read_bytes().lower()):
        raise ValueError('Unexpected cold stage margin trace')


def cold(root, n, lab, directional=False, save=2605, restart=None):
    if restart is None:
        restart = save+1
    files, inv, _, shelf = expected(root/f'open2269{lab}', n, True)
    saved = decode(files[f'{PREFIX}-1.bin'], KEY, 1)[1]
    check_files(root/f'mount{restart}{lab}/post', files, inv)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{restart}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != 3600 or rooms != [94, 99, 0]
            or any(r[:2] != (n, i) for i, r in enumerate(rows))
            or any(r[3] != i or r[60] >> 31 or shelf+1 in r[16:48]
                   for i, r in enumerate(play))):
        raise ValueError(f'Unexpected cold route {lab}')
    for run in (save, restart):
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError('Emulator memory error')
    metrics = measure(play, n, saved, directional)
    stops, pool, stage, refusals, evictions, minimum, *gaps = metrics
    tv_towns = {2647: 'BC', 2655: 'BCVY', 2663: 'BCVY'}
    expected_pool = 204 if lab in tv_towns.get(restart, '') else 216
    if stops != 3 or pool != expected_pool or refusals or evictions or any(gaps[:3]):
        raise ValueError(f'Cold fallback regression {lab} {metrics}')
    return [restart, lab, 1]+metrics


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    directional = '--direction' in sys.argv
    writer.writerow(['run', 'profile', 'after_save', 'matched', 'pool_kib', 'min_stage',
                     'refusals', 'model_evictions', 'min_active', 'gap0', 'gap1', 'gap2', 'gap3']
                    + (['gap4', 'gap5', 'gap3_not_ahead', 'removals'] if directional else []))
    if '--routing' in sys.argv:
        if directional:
            raise SystemExit('Use --routing separately from --direction')
        compare_routing(Path(sys.argv[1]), writer)
        raise SystemExit
    runs = (2407, 2416, 2417, 2418, 2423, 2458, 2459) if directional else (
        2393, 2394, 2395, 2396, 2400, 2402, 2403, 2407, 2408)
    if '--tight' in sys.argv:
        runs = (2605, 2614)
    for run in runs:
        for n, lab in enumerate('ABCDUVYZ'):
            writer.writerows(check(Path(sys.argv[1]), run, n, lab, directional))
            if run in (2605, 2614):
                writer.writerow(cold(Path(sys.argv[1]), n, lab, directional, run))
