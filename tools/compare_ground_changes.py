"""Check asynchronous ground changes and full-pocket safety in EUR WA."""
import argparse
from pathlib import Path

from compare_turn_pickup import read

EMPTY = 0x7ffe
FRUIT = 0x2001
MASKS = (0xfffffff9, 0xffffffdd, 0xffffffff, 0xffffffff)


def expect(rows, start, end, mask):
    if any(r[6] != mask or r[0] != bin(mask).count('1') for r in rows[start:end]):
        raise ValueError(f'Wrong live pieces in [{start}, {end})')


def external(rows, i, baseline):
    mask = MASKS[i]
    hidden = mask & ~(0x40 if i < 2 else 0x10c)
    if any(r[5] != FRUIT or r[8] != (0x40 if i < 2 else 4) for r in rows[1020:1100]):
        raise ValueError('Missing obstruction')
    if any(r[2] != rows[1020][2] or r[15] for r in rows[1020:1700]):
        raise ValueError('Input or pocket change')
    if any(r[5] != EMPTY for r in rows[1100:1125]):
        raise ValueError('Failed to clear fruit')
    if i == 1:
        if any(r[5] != FRUIT for r in rows[1125:1700]):
            raise ValueError('Missing short-gap control')
    elif any(r[5] != EMPTY for r in rows[1125:1700]):
        raise ValueError('Unexpected item')
    if i == 3 and (any(r[7] != 0x2002 for r in rows[1020:1400]) or rows[1400][7] != EMPTY):
        raise ValueError('Second obstruction')
    release = 1400 if i == 3 else 1100
    expect(rows, 1020, 1700 if baseline or i == 1 else release+35, hidden)
    expect(rows, 2320, 2400, hidden if i == 1 else mask)
    if baseline or i == 1:
        return
    expect(rows, release+90, 1700, mask)
    if any(r[8] or r[12] for r in rows[release+100:1700]):
        raise ValueError('Retry still armed')
    return next(t for t in range(release, 1700) if rows[t][6] == mask)-release


def pickup(rows, i):
    full = i % 2 == 0
    mask = MASKS[i]
    hidden = mask & ~(0x40 if i < 2 else 0x10c)
    if full:
        if (rows[1158][3] != 63 or rows[1324][3] != 6 or
                any(r[5] != EMPTY for r in rows[1138:1343]) or
                any(r[5] != FRUIT or r[2] != 0x2f28 for r in rows[1343:1710])):
            raise ValueError('Wrong cancellation path')
    press, clear = (1740, 1920) if full else (1130, 1480)
    if (rows[press][15] != 2048 or rows[press+1][3] != 61 or
            any(r[2] != FRUIT or r[5] != EMPTY for r in rows[press+8:])):
        raise ValueError('Pickup transfer')
    expect(rows, 1020, clear+1, hidden)
    expect(rows, clear+(1 if i < 2 else 3), len(rows), mask)


def multiple(rows, i):
    mask = MASKS[i]
    kept = 0x8000 if i%2 else 0
    watched = 0xc000 | (0x40 if i < 2 else 4)
    expect(rows, 1020, 1100, mask & ~(0xc000 | (0x40 if i < 2 else 0x10c)))
    if any((r[5], r[7], r[9], r[10]) != (FRUIT, 0x2003, 0x2004, watched)
           for r in rows[1020:1100]):
        raise ValueError('Missing simultaneous blockers')
    if any(r[5] != EMPTY or r[7] != EMPTY or r[9] != (0x2004 if kept else EMPTY) or r[6]&kept
           for r in rows[1100:1700]):
        raise ValueError('Persistent obstruction')
    expect(rows, 1340, 1700, mask & ~kept)
    expect(rows, 2320, 2400, mask & ~kept)
    if any(r[10] != kept for r in rows[1340:1700]):
        raise ValueError('Wrong remaining watches')


def live(rows, i, run):
    mask = MASKS[i]
    hidden = mask & ~(0x40 if i < 2 else 0x10c)
    manual = i%2 == 1
    late = run >= 1685
    start = 1129 if late and manual else 730
    expect(rows, 660, start+1, mask)
    if rows[start-1][5] != EMPTY or rows[start][5] != FRUIT:
        raise ValueError('Ground injection')
    if manual and rows[1130][15] != 2048:
        raise ValueError('Missing Y')
    if run == 1683:
        # Original failure. Furniture gets picked up and fruit stays.
        expect(rows, start, 1131, mask)
        if manual and (rows[1240][2] != (0x2d42 if i == 1 else 0x2f28)
                       or rows[1240][5] != FRUIT):
            raise ValueError('Baseline did not reproduce')
        return
    if late and not manual:
        if rows[735][5] != EMPTY:
            raise ValueError('Short obstruction')
        expect(rows, start, 1700, mask)
    else:
        expect(rows, start+80, 1240, hidden)
        if any(r[2] != EMPTY or r[5] != FRUIT for r in rows[start:(1260 if late else 1131)]):
            raise ValueError('Premature pickup')
    if late and manual and run == 1685:
        expect(rows, 1240, 1700, hidden)
        if rows[1600][2] != EMPTY or rows[1600][5] != FRUIT:
            raise ValueError('Early Y took furniture')
        return
    if manual:
        press = 1260 if late else 1130
        if rows[press][15] != 2048 or rows[press+1][3] != 61 or rows[press+8][2] != FRUIT:
            raise ValueError('Wrong item or pickup action')
    expect(rows, 1500, 1700, mask)
    expect(rows, 2300, 2400, mask)
    if any(r[5] != EMPTY or r[2] != (FRUIT if manual else EMPTY) for r in rows[1500:1700]):
        raise ValueError('Pocket or ground mismatch')
    if i >= 2 and any(not rows[t][9] or rows[t][10:12] != (2, 2) for t in (700, 1600, 2350)):
        raise ValueError('Broken tabletop links')


def doorway(rows, i, run):
    mask = MASKS[i]
    start = 730 if i%2 else (100 if run != 1704 else 1)
    building = 0x51 if run != 1704 else (0x5e if i < 2 else 0x60)
    for t, r in enumerate(rows):
        if r[5] != (building if start <= t < 1250 else 0xfc):
            raise ValueError('Missing structure change')
        if r[2] != EMPTY or r[7] != EMPTY or r[15]:
            raise ValueError('Pocket, ground or input changed')
    if run == 1702:
        expect(rows, 660, 1700, mask)
        return
    if i%2:
        expect(rows, 660, start+1, mask)
    hidden = mask & ~(0x60 if i == 0 else 0x40 if i == 1 else 0x10c)
    expect(rows, max(start+64, 660), 1250, hidden)
    if i >= 2 and any(any(r[9:12]) for r in rows[810:1250]):
        raise ValueError('Live table or children on doorway')
    for first, last in ((1400, 1700), (2300, 2400)):
        expect(rows, first, last, mask)
        if i >= 2 and any(not r[9] or r[10:12] != (2, 2) for r in rows[first:last]):
            raise ValueError('Failed to relink tabletop group')
    if any(r[6] for r in rows[1920:2000]):
        raise ValueError('Missing distance unload')


def project(rows, i, run):
    """A regular street lamp entry and a separate town project at the same cell."""
    mask = MASKS[i]
    table = i >= 2
    removed = 0x10c if table else 0x40
    mismatch = run == 1852
    early = run == 1853
    start = 0 if early else 730 if mismatch or i % 2 else 100
    for t, row in enumerate(rows):
        active = start <= t < 1250
        stale = mismatch and 100 <= t < start
        building = 0x1be if active else 0xbd if stale else 0xfc
        state = int(active or (early and t < 1650))
        if mismatch and (active or stale):
            state = 2 if t < 940 else 4
        if row[5] != building or row[13:15] != (state, 0x1be if state else 0xfc):
            raise ValueError(f'Unexpected project or building at {t}')
        if row[2] != EMPTY or row[7] != EMPTY or row[15]:
            raise ValueError(f'Pocket, ground or input changed at {t}')
    if early:
        if any(row[6] & removed for row in rows[:1250]):
            raise ValueError('Furniture admitted over a project')
    else:
        expect(rows, 80, start+1, mask)
    if run == 1850:
        expect(rows, start, 1700, mask)
        return
    expect(rows, start+80, 1250, mask & ~removed)
    for row in rows[start+80:1250]:
        if row[8] != (4 if table else 0x40) or (table and any(row[9:12])):
            raise ValueError('Wrong dormant project group')
    expect(rows, 1920, 2000, 0)
    for first, last in ((1400, 1700), (2300, 2400)):
        expect(rows, first, last, mask)
        for row in rows[first:last]:
            if row[8] or (table and (not row[9] or row[10:12] != (2, 2))):
                raise ValueError('Project removal failed to restore the complete group')
    hide = next(t for t in range(start, 1250) if not rows[t][6] & removed)
    restore = next(t for t in range(1250, 1700) if rows[t][6] == mask)
    linked = next(t for t in range(1250, 1700) if rows[t][6] == mask and
                  (not table or rows[t][10:12] == (2, 2)))
    print(f'R{run} hidden after {hide-start}, full count after {restore-1250}, linked after {linked-1250}')


def obstruction(rows, i, run):
    """Compare admission, live retirement and local recovery for walls and locks."""
    lock = run in (1890, 1891, 1892)
    baseline = run in (1854, 1890)
    pulse = run == 1892
    mask = MASKS[i]
    table = i >= 2
    late = pulse or i % 2
    start = 730 if late else 0
    affected = 0x10c if table else 0x40
    hidden = mask & ~affected
    for t, row in enumerate(rows):
        blocked = start <= t < 1250
        if lock:
            if pulse:
                blocked = 600 <= t < 605 or (blocked and not 1100 <= t < 1120)
            if row[13] != int(blocked) or (blocked and row[14] == 0xffffffff):
                raise ValueError(f'Unexpected lock state at {t}')
            if row[5] != (row[14] if blocked else 0xffffffff):
                raise ValueError(f'Unexpected lock index at {t}')
        elif row[5] != int(blocked) or row[13] != (2 if blocked else 20):
            raise ValueError(f'Unexpected wall or attribute at {t}')
        if row[2] != EMPTY or row[7] != EMPTY or row[15]:
            raise ValueError(f'Pocket, ground or input changed at {t}')
    if late:
        expect(rows, 80, start+1, mask)
    elif any(row[6] & affected for row in rows[:1250]):
        raise ValueError('Restored through an existing obstruction')
    if baseline:
        expect(rows, 80, 1700, mask if late else hidden)
        if any(row[12] for row in rows[80:1700]):
            raise ValueError('Unexpected baseline retry')
    else:
        expect(rows, start+80, 1250, hidden)
        for row in rows[start+80:1250]:
            if row[8] != (4 if table else 0x40) or not row[12] or (table and any(row[9:12])):
                raise ValueError('Wrong group or retry state while obstructed')
        expect(rows, 1400, 1700, mask)
        hide = next(t for t in range(start, 1250) if not rows[t][6] & affected)
        back = next(t for t in range(1250, 1700) if rows[t][6] == mask)
        print(f'R{run} hidden after {hide-start}, full count after {back-1250}')
    expect(rows, 1920, 2000, 0)
    expect(rows, 2300, 2400, mask)
    for row in rows[2300:] + (rows[1400:1700] if not baseline else []):
        if row[8] or row[12] or (table and (not row[9] or row[10:12] != (2, 2))):
            raise ValueError('Ground recovery left dormant records or detached children')


def lock_toggle(rows, i, baseline):
    mask = MASKS[i]
    hidden = mask & ~(0x40 if i < 2 else 0x10c)
    start = 730 if i % 2 else 0
    for t, row in enumerate(rows):
        enabled = 890 <= t < 1170
        locked = start <= t < 1510
        flags = int(enabled) if baseline else (5 if enabled else 8 + 2*int(locked))
        if row[13] != flags or row[5] != (0 if locked else 0xffffffff):
            raise ValueError(f'Unexpected lock or toggle at {t}')
        if row[2] != EMPTY or row[7] != EMPTY or row[15]:
            raise ValueError(f'Unexpected item or input at {t}')
    if start:
        expect(rows, 80, start+1, mask)
    expect(rows, start+80, 890, hidden)
    expect(rows, 1000, 1170, hidden if baseline else mask)
    expect(rows, 1250, 1510, hidden)
    expect(rows, 1620, 1700, mask)
    expect(rows, 1920, 2000, 0)
    expect(rows, 2300, 2400, mask)
    if i >= 2:
        visible = rows[1620:1700] + rows[2300:] + ([] if baseline else rows[1000:1170])
        if any(not row[9] or row[10:12] != (2, 2) for row in visible):
            raise ValueError('Lock toggle detached tabletop furniture')


def lock_cache(rows, i, run):
    # Check the raw lookup, stored lock and furniture separately after a setting change.
    mask = MASKS[i]
    hidden = mask & ~(0x40 if i < 2 else 0x10c)
    initial = run != 1900
    start = 730 if initial or i % 2 else 0
    on, off = (1000, 1190) if initial else (890, 1170)
    for t, row in enumerate(rows):
        enabled = (initial and t < 710) or on <= t < off
        locked = start <= t < 1510
        # R1897 kept executing the initial bypass, including during ClearLockedSpot.
        stored = locked or (run == 1897 and t >= 1510)
        # The driver toggles inside the input callback, after the plugin's poll.
        stale = run == 1897 or (run >= 1899 and t == off)
        restriction = locked and not enabled and not stale
        lookup = restriction or (run >= 1899 and t == on)
        flags = (5 if enabled else 8) | (16 if stored else 0) | (2 if restriction else 0)
        if row[13] != flags or row[14] != (0 if t >= start else 0xffffffff):
            raise ValueError(f'R{run} lock flags at {t}: {row[13]} vs {flags}')
        if row[5] != (0 if lookup else 0xffffffff):
            raise ValueError(f'R{run} raw lookup at {t}')
        if row[2] != EMPTY or row[7] != EMPTY or row[15]:
            raise ValueError(f'R{run} item or input at {t}')
    if start:
        expect(rows, 80, start+1, mask)
    for a, b in ((on+110, off), (1620, 1700), (2300, 2400)):
        expect(rows, a, b, mask)
        if i >= 2 and any(not r[9] or r[10:12] != (2, 2) for r in rows[a:b]):
            raise ValueError('Missing support links')
    for a, b in ((start+80, on), (off+80, 1510)):
        expect(rows, a, b, mask if run == 1897 else hidden)
        if run != 1897 and i >= 2 and any(any(r[9:12]) for r in rows[a:b]):
            raise ValueError('Orphaned upper piece')
    expect(rows, 1920, 2000, 0)


def lock_menu(direct, menu):
    for t, (a, b) in enumerate(zip(direct, menu)):
        # Menu requests go through the regular callback on the following update.
        flags = (32 if t >= 100 else 0) | (64 if 890 <= t < 1170 else 0)
        expected = direct[t-1][13] if t in (890, 1170) else a[13]
        if b[13] != (expected | flags):
            raise ValueError(f'Unexpected menu state at {t}')
        # Actor addresses can change between processes. Compare presence instead.
        if a[:9] != b[:9] or bool(a[9]) != bool(b[9]) or a[10:13] != b[10:13] or a[14:] != b[14:]:
            raise ValueError(f'Menu and direct toggle diverged at {t}')


def lock_save(folder, i):
    mask = MASKS[i]
    hidden = mask & ~(0x40 if i < 2 else 0x10c)
    save = read(folder/'Pa1894.bin', 1200)
    expect(save, 80, 731, mask)
    expect(save, 810, 1200, hidden)
    for t, row in enumerate(save):
        button = 8 if 960 <= t < 964 else int(t >= 1068 and (t-1068) % 100 < 4)
        if row[15] != button or row[5] != (0xffffffff if t < 730 else 0):
            raise ValueError(f'Save input or lock mismatch at {t}')
    cold = read(folder/'Pa1895.bin', 2400)
    if any(row[5] != 0xffffffff or row[13] or row[14] != 0xffffffff or row[15] for row in cold):
        raise ValueError('Temporary lock survived restart or input was injected')
    expect(cold, 100, 1700, mask)
    expect(cold, 1920, 2000, 0)
    expect(cold, 2300, 2400, mask)
    if i >= 2 and any(not row[9] or row[10:12] != (2, 2) for row in cold[100:1700]+cold[2300:]):
        raise ValueError('Missing table or attachment on restart')



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='U V Y Z')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--locks', action='store_true', help='Check only native tile lock changes')
    group.add_argument('--walls', action='store_true', help='Check only native wall changes')
    group.add_argument('--projects', action='store_true', help='Check only the R1850-53 project trials')
    args = parser.parse_args()
    for i, folder in enumerate(args.profiles):
        if args.locks:
            lock_save(folder, i)
            lock_toggle(read(folder/'Pa1893.bin', 2400), i, True)
            lock_toggle(read(folder/'Pa1896.bin', 2400), i, False)
            lock_menu(read(folder/'Pa1900.bin', 2400), read(folder/'Pa1901.bin', 2400))
            for run in range(1897, 1901):
                lock_cache(read(folder/f'Pa{run}.bin', 2400), i, run)
            print(folder, 'temporary lock save, restart and both bypass startup states passed')
        if args.walls or args.locks:
            runs = (1854, 1855) if args.walls else (1890, 1891, 1892)
            for run in runs:
                obstruction(read(folder/f'Pa{run}.bin', 2400), i, run)
            continue
        if args.projects:
            for run in range(1850, 1854):
                project(read(folder/f'Pa{run}.bin', 2400), i, run)
            continue
        external(read(folder/'Pa1679.bin', 2400), i, True)
        delay = external(read(folder/'Pa1680.bin', 2400), i, False)
        pickup(read(folder/'Pa1681.bin', 2400), i)
        multiple(read(folder/'Pa1682.bin', 2400), i)
        for run in range(1683, 1687):
            live(read(folder/f'Pa{run}.bin', 2400), i, run)
        for run in range(1702, 1705):
            doorway(read(folder/f'Pa{run}.bin', 2400), i, run)
        print(folder, f'{delay} updates' if delay else 'temporary gap refused')


if __name__ == '__main__':
    main()
