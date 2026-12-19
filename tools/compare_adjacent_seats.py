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


def compare(root):
    peak = 0
    for pair, labs in enumerate(('AB', 'CD', 'UV', 'YZ')):
        room = capture(root, labs[0], 2006)
        check(room, pair)
        for run in (2006, 2007):
            town = capture(root, labs[1], run)
            check(town, pair, run == 2007)
            for t in range(520, 1160):
                a, b = room[t], town[t]
                if a[2:7] != b[2:7] or a[14:] != b[14:]:
                    raise ValueError(f'R{run} {labs} movement difference at {t}')
            xyz = [np.asarray(r[520:1160], dtype='<u4')[:, 11:14].copy().view('<f4')
                   for r in (room, town)]
            error = np.abs(xyz[0]+[1056, 112, 608]-xyz[1]).max()
            if not error <= .001:
                raise ValueError('Player drift')
            peak = max(peak, error)
        blocked = capture(root, str(pair), 2008)
        check(blocked, pair, True)
        original = capture(root, labs[1], 2005)
        check(original, pair)
        for t in range(520, 1360):
            a, b = original[t], blocked[t]
            if a[2:6] != b[2:6] or a[10:] != b[10:]:
                raise ValueError(f'Changed blocked exit {pair} at {t}')
    print('8 paired seat visits, 8 villager refusals and retries, peak axis error', peak)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
