"""Verify two adjacent chairs, player turns and villager-blocked landings."""
from pathlib import Path
import sys

import numpy as np

from compare_turn_pickup import read


def capture(root, lab, run):
    length = 1600 if run in (2005, 2008) else 1400
    return read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', length)


def check(rows, pair, expect_fix=None):
    npc = len(rows) == 1600
    period = 420 if npc else 320
    seats = (0x29ef, 0x2a6a) if pair < 2 else (0x2a6a, 0x29ef)
    active = rows[520][8:10]
    if not all(active) or active[0] == active[1]:
        raise ValueError('Missing distinct seat actors')
    end = 520+2*period
    if any(r[8:10] != active or r[2] != 0x7ffe for r in rows[520:end]):
        raise ValueError('Seated pickup changed the seats or inventory')
    for j, seat in enumerate(seats):
        start = 520+j*period
        part = rows[start:start+period]
        east = (pair % 2 == 1) != bool(j)
        delay = 17 if seat == 0x2a6a else 0
        side = 0x10000000 if east else 0x20000000
        if (part[90][3:5] != (2048, 174) or part[130][3] != side or
                part[131+delay][15] != 127 or part[220][3] != 0x80000000):
            raise ValueError('Missing seated pickup, refusal or front exit input')
        stand = 221+delay
        if npc:
            x = 1296 + j*(32 if pair % 2 else -32)
            if (any(r[7] != (x << 16 | 1008) for r in part[200:295]) or
                    part[295][7] != (x << 16 | 1104) or part[stand][15] != 127 or
                    part[315][3] != 0x80000000):
                raise ValueError('Missing villager obstruction or clear retry')
            stand = 316
        if part[stand][15] != 125 or part[stand+1][15] != 126 or part[-1][15] != 6:
            raise ValueError('Failed to stand')
        if expect_fix is not None:
            if any(r[10] != int(t >= stand) for t, r in enumerate(part) if t):
                raise ValueError('Landing reserved at wrong time')
            owner_field = 6 if npc else 7
            turns = missing = 0
            for r in part:
                if r[15] in (123, 124, 125, 126, 127, 174):
                    turns += r[15] == 174
                    if r[owner_field] != active[1-j]:
                        if expect_fix or r[15] != 174 or r[owner_field]:
                            raise ValueError('Wrong seat owner')
                        missing += 1
            if turns != 32*bool(delay) or missing != (0 if expect_fix else 30*bool(delay)):
                raise ValueError('Unexpected turn or ownership duration')
    if (rows[end+21][2] != seats[0] or rows[end+121][2] != seats[1]
            or any(rows[-1][8:10]) or rows[-1][10]):
        raise ValueError('Pickup or landing release failed')


def coordinates(rows):
    return np.asarray(rows, dtype='<u4')[:, 11:14].copy().view('<f4')


def check_empty(rows, outside):
    offset = np.array([1056, 112, 608]) if outside else np.zeros(3)
    if any(r[3] or r[8] or r[9] or r[15] != 6 for r in rows):
        raise ValueError('Expected idle player before placing the seats')
    for t, pos in enumerate(coordinates(rows)-offset):
        block, tick = divmod(t, 10)
        x = 208 + 32*((block//4) % 3)
        z = 368 - 32*(block//12) + 31 + 2*(block % 4)
        if not outside and x == 208 and tick:
            z = min(z, 401)
        if tuple(pos) != (x, 0, z):
            raise ValueError(f'Unexpected idle position at {t}: {pos}')


def check_west(root, labs):
    # The approach was corrected while idle, before any walking input.
    for outside, lab in enumerate(labs):
        old = capture(root, lab, 2004)
        z = coordinates(old)[840:857, 2]-608*outside
        entry = next(t for t in range(840, 900) if old[t][15] == 121)
        if z[0] != 405 or any(z[1:] != (405 if outside else 401)) or entry != 868+2*outside:
            raise ValueError(f'Unexpected R2004 west entry in {lab}')


def flower_retry(root):
    for run in (2009, 2010, 2011, 2012, 2013):
        rows = read(root/f'azdenseD/user/sdmc/Vapecord/Pa{run}.bin', 2080 if run == 2013 else 1640)
        check_empty(rows[:240], True)
        # Never score the open side as a blocked exit when Display was refused.
        if any(r[2] != 0x2a6a or r[8] for r in rows[378:500]):
            raise ValueError(f'Lost the stool or admitted a blocked seat in R{run}')
        if run >= 2010:
            reason = 5 if run == 2010 else 5 + (4 << 8)
            if any(r[7] != reason for r in rows[378:500]):
                raise ValueError(f'Missing R{run} blocked placement')
        if run == 2012 and rows[378][10] != 0xae:
            raise ValueError('Expected yellow cosmos with no wall, lock or town reservation')
    if rows[522][3] != 2048 or rows[523][15] != 61 or rows[800][3] != 1:
        raise ValueError('Missing flower pickup or Display retry')
    for t in range(240, 940):
        if rows[t][2] != (0x2a6a if t < 818 else 0x7ffe):
            raise ValueError(f'Wrong stool ownership at {t}')
        if rows[t][10] != (0x7ffe if t < 530 else 0xd293e):
            raise ValueError(f'Wrong flower ownership at {t}')
    if rows[818][7] != 10 or not rows[818][8]:
        raise ValueError('Retry failed')
    return rows[680:]


def check_relocated(root, pair, labs):
    if pair % 2 == 0:
        check_west(root, labs)

    def visit(lab, run=2009):
        rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', 1640)
        check_empty(rows[:240], lab == labs[1] or run == 2011)
        return rows[240:]

    room = visit(labs[0])
    check(room, pair)
    if labs[1] == 'D':
        towns = [flower_retry(root), *(visit(lab, 2011) for lab in 'BVZ')]
    else:
        towns = [visit(labs[1])]
    for town in towns:
        check(town, pair, True)
    return max(movement(room[520:1160], town[520:1160]) for town in towns)


def movement(room, town):
    for t, (a, b) in enumerate(zip(room, town, strict=True)):
        if a[2:7] != b[2:7] or a[14:] != b[14:]:
            raise ValueError(f'Movement difference at visit offset {t}')
    error = np.abs(coordinates(room)+[1056, 112, 608]-coordinates(town)).max()
    if not error <= .001:
        raise ValueError('Player drift')
    return error


def compare(root):
    peak = 0
    for pair, labs in enumerate(('AB', 'CD', 'UV', 'YZ')):
        room = capture(root, labs[0], 2006)
        check(room, pair)
        for run in (2006, 2007):
            town = capture(root, labs[1], run)
            check(town, pair, run == 2007)
            peak = max(peak, movement(room[520:1160], town[520:1160]))
        peak = max(peak, check_relocated(root, pair, labs))
        blocked = capture(root, str(pair), 2008)
        check(blocked, pair, True)
        original = capture(root, labs[1], 2005)
        check(original, pair)
        for t in range(520, 1360):
            a, b = original[t], blocked[t]
            if a[2:6] != b[2:6] or a[10:] != b[10:]:
                raise ValueError(f'Changed blocked exit {pair} at {t}')
    print('8 original and 14 relocated seat visits, flower pickup and retry, 8 villager refusals, peak axis error', peak)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
