"""Check the EUR WA narrow-pool turn back toward a skipped row in Azahar."""
import argparse
from pathlib import Path

from check_dual_tables import (mask, near_gaps, point, read_tables, verify_bank_route,
                               verify_openings, verify_tv_source)
from check_north_return import turnover

ROW_BITS = 15 << 32
START = 3582


def reversed_input(tick, rapid, z):
    if rapid:
        south = tick < 3636 or 3660 <= tick < 3684 or 3708 <= tick < 3730
    else:
        south = tick < 3684
    if south:
        return 0x80000000 if z < 1366 else 0
    return 0x40000000 if z > 730 else 0


def crossing(rows, rapid, contact):
    """Check physical motion as well as the injected stick commands."""
    for t in range(START, 3850):
        r = rows[t]
        expected = reversed_input(t, rapid, point(r, 5)[2])
        if contact and 3684 <= t < 3702:
            expected = 0x10000000
            if t >= 3686 and point(r, 5)[0] != 1329:
                raise ValueError(f'Unexpected table contact at {t}')
        if r[4] != expected:
            raise ValueError(f'Incorrect reversal input at {t}')
    turns = (3582, 3636, 3660, 3684, 3708, 3730) if rapid else (3582, 3684)
    if contact:
        turns = (3582, 3702)
    for i, t in enumerate(turns):
        delta = point(rows[t+18], 5)[2] - point(rows[t], 5)[2]
        if delta * (-1 if i % 2 else 1) < 16:
            raise ValueError(f'Player did not turn at {t}')


def measure(root, run, label, rapid):
    secondary = 204 if run % 4 else 208
    rows, links, _, seen = read_tables(root, run, 3, label, 764, secondary, 384-secondary,
                                      missed_stops=(3750,))
    crossing(rows, rapid, run >= 5560)
    verify_bank_route(rows)
    verify_openings(root/f'azdense{label}/user/sdmc/Vapecord/Hp{run}.bin', rows, {})
    if not links or seen != 48 or {r[61] for r in rows if r[61]} != {523, 531}:
        raise ValueError(f'R{run} unexpected obstructions or missing pieces')
    for r in rows:
        t = r[3]
        if r[16] or r[55]:
            raise ValueError(f'R{run} unexpected input at {t}')
        if t >= 110 and (r[54] != 398812 or r[50] < 128*1024 or not r[59]):
            raise ValueError(f'R{run} changed reserves at {t}')
        for record, slot, z in ((10, 57, 816), (18, 13, 944)):
            if (point(r, slot)[:2] != ((1392, z) if t < 4200 else (0, 0))
                    or t < 4200 and mask(r, 10) & (3 << record)):
                raise ValueError(f'R{run} incorrect blocking at {t}')
    return rows


def return_tick(rows):
    return next((r[3] for r in rows[START:3636]
                 if (mask(r, 19) & mask(r, 25) & ROW_BITS) == ROW_BITS), None)


def compare(control, revised, rapid):
    for a, b in zip(control, revised, strict=True):
        if any(a[k] != b[k] for k in (4, 5, 7)):
            raise ValueError(f'Input or trajectory changed at {a[3]}')
    if return_tick(control) != 3587 or return_tick(revised) != 3608:
        raise ValueError('Unexpected turn recovery')
    if (mask(control[START], 10) & ROW_BITS) != 6 << 32 or mask(revised[START], 10) & ROW_BITS:
        raise ValueError('Missing difference at reversal')
    if not 935 < point(revised[3608], 5)[2] < 936:
        raise ValueError('Changed recovery distance')
    for r in revised[3608:3731]:
        if (mask(r, 19) & mask(r, 25) & ROW_BITS) != ROW_BITS:
            raise ValueError(f'Returned row dropped again at {r[3]}')
    if not rapid and point(revised[3684], 5)[2] < 37*32:
        raise ValueError('Did not reach the returned row')
    if point(revised[3850], 5)[2] > 730:
        raise ValueError('Did not rejoin the normal route')


def screen(root, pair, ffmpeg):
    """Compare the incoming bottom edge while the row is absent or reloading."""
    import numpy as np
    from check_screen_turns import marked_frames

    targets = range(3582, 3801)
    def capture(run, label):
        movie = root/f'azdense{label}/turn{run}.mkv'
        return {t: frame[180:].copy() for t, frame in
                marked_frames(movie, ffmpeg, targets, skip_seconds=120)}
    before, after = [capture(*trial) for trial in pair]
    for t in targets:
        diff = np.abs(before[t].astype('i2') - after[t])
        if pair[0][0] == 5560 and (3651 <= t <= 3665 or 3734 <= t <= 3749):
            # A loose snowball crosses this part of the lower edge twice.
            # Keep the discrepancy explicit and check the rest of the crop.
            columns = np.where(diff.max(axis=2) > 60)[1]
            if not len(columns) or columns.min() < 242 or columns.max() > 283:
                raise ValueError(f'Changed snowball interval at {t}')
            continue
        if diff.mean() > 2 or diff.max() > 60:
            raise ValueError(f'{pair} changed lower edge at {t}')


PAIRS = (((5528, 'D'), (5532, 'B')), ((5530, 'Z'), (5534, 'V')),
         ((5536, 'C'), (5540, 'A')), ((5538, 'Y'), (5542, 'U')),
         ((5560, 'D'), (5564, 'B')), ((5562, 'Z'), (5566, 'V')),
         ((5592, 'D'), (5596, 'B')))


def no_table(root, run, label, present):
    """Hold back the table only during the approach. End scoring at the reset."""
    from check_mixed_tables import ROW, tables, verify_recovery

    verify_recovery(root, run, label, root/'tables2926Z', *tables(root, 3))
    path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 6720]
    if [r[3] for r in rows] != list(range(6720)):
        raise ValueError(f'R{run} incomplete control')
    if any(r[55] != (1360 | (1200 << 16) if 3569 <= r[3] < 3800 else 0) for r in rows):
        raise ValueError(f'R{run} wrong control point')
    for t in range(3582, 3720):
        r = rows[t]
        if r[16] or r[4] != present[t][4] or mask(r, 10) & (3 << 34):
            raise ValueError(f'R{run} control footprint or input at {t}')
        if t <= 3684 and (r[5], r[7]) != (present[t][5], present[t][7]):
            raise ValueError(f'R{run} changed approach at {t}')
    if not any(r[61] == 291 for r in rows[3569:3800]):
        raise ValueError(f'R{run} table exclusion was never attempted')
    if not 1388 <= point(rows[3701], 5)[0] < 1389:
        raise ValueError(f'R{run} player never crossed table edge')


def audit(root, ffmpeg=None):
    for pair in PAIRS:
        rapid = 5536 <= pair[0][0] < 5560
        rows = [measure(root, run, label, rapid) for run, label in pair]
        compare(*rows, rapid)
        for i, trace in enumerate(rows):
            verify_tv_source(trace, programme=(2,))
            if near_gaps(trace[2520:], 10, 18, 4200):
                raise ValueError(f'{pair[i]} missing nearby furniture')
            loads, short = turnover(trace[2519:])
            refused = sum((r[56] & 255) == 53 for r in trace[2520:])
            expected = (160, 4, 8) if rapid else (177-i, 7-i, 13)
            if pair[0][0] >= 5560:
                expected = (177-i, 9-2*i, 13)
            if (loads, len(short), refused) != expected:
                raise ValueError(f'{pair[i]} changed loading cost')
        if pair[0][0] in (5560, 5562):
            run, label = (5596, 'A') if pair[0][0] == 5560 else (5598, 'U')
            no_table(root, run, label, rows[1])
        if ffmpeg:
            screen(root, pair, ffmpeg)
        print(f'{pair} passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    audit(args.root, args.ffmpeg)
