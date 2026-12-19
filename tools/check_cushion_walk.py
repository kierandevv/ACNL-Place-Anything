"""Compare westward snowball deflection and the following eastward cushion entry."""
from pathlib import Path
import struct
import sys

from check_cluster_walk import check_recovery
from check_slot_wait import ROW, path

TRACE = struct.Struct('<Iff8IffIff')
LABS = 'ABCDUVYZ'
CENTRE = (1072., 944.)


def read(root, run, lab):
    records = check_recovery(root, run, lab)
    if records[40][:3] != (0x2d42, 33, 29):
        raise ValueError('Unexpected cushion layout')
    log = (root/f'wall{run}{lab}.log').read_bytes()
    if b'unmapped' in log.lower() or b'Exception Type:' in log or b'ModuleFtr' not in log:
        raise ValueError('Check emulator log')
    rows = list(TRACE.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
    if len(rows) != 4200:
        raise ValueError('Incomplete cushion trace')
    for t, r in enumerate(rows):
        if (r[0] & 0x0fffffff) != (LABS.index(lab) << 16 | t) or r[13] >> 31:
            raise ValueError('Unexpected sample or actor')
        if run != 2559 and r[10] & (1 << 29):
            raise ValueError('Unexpected handoff in control')
        if r[9] >> 16 and (r[9] >> 16 != 41 or not (r[4] & r[6] & 256)):
            raise ValueError('Invalid seat owner or missing cushion')
    return rows


def player(row):
    return (row[0] >> 28, *row[1:3], row[8], row[9])


def seated(row):
    return row[1:3] == CENTRE and row[8] == (174 << 8 | 124) and row[9] >> 16 == 41


def check_entry(rows, lab):
    if lab in 'AB':
        if any(r[9] >> 16 for r in rows[:3540]):
            raise ValueError('Unexpected seat on clear route')
        return
    start = 537 if lab in 'CD' else 534
    if (rows[start][8] & 255 != 121 or rows[start+2][8] >> 8 != 171 or
            not seated(rows[810]) or rows[945][8] & 255 != 125 or
            rows[947][8] >> 8 != 175 or rows[973][1:3] != (1040., 944.) or
            rows[974][9] >> 16 or rows[1324][8] & 255 != 121):
        raise ValueError('Unexpected seating sequence')
    for t, r in enumerate(rows[:3540]):
        owns = start < t < 974 or t >= 1325
        if bool(r[9] >> 16) != owns:
            raise ValueError('Lost seat ownership')
        if owns and r[10] & (1 << 29) and (r[10] >> 16 & 255) == 41:
            raise ValueError('Occupied cushion reused')
    if not all(seated(rows[t]) for t in range(1440, 3540, 190)):
        raise ValueError('Unseated at turn target')


def check_landing(rows, lab, ball=None):
    if ball is None:
        ball = 11 + 3*(LABS.index(lab) % 2)
    late = lab in 'UV'
    blocked = lab in 'ABCD'
    placed = 955 if late else 880
    z = 928 if lab in 'CD' else 1008 if lab in 'YZ' else 944
    if rows[placed][ball:ball+2] != (1040, z) or rows[1010][ball:ball+2] != (1456, 1072):
        raise ValueError('Missing snowball control')
    if not seated(rows[810]) or rows[910][0] >> 28 != 2 or rows[1020][0] >> 28 != 2:
        raise ValueError('Missing seated approach or west input')
    if blocked:
        if rows[945][8] & 255 != 127 or rows[946][8] >> 8 != 178:
            raise ValueError('Missing blocked exit')
        for r in rows[945:1010]:
            if r[1:3] != CENTRE or r[9] >> 16 != 41 or r[ball:ball+2] != (1040, z):
                raise ValueError('Moved during blocked exit')
    start = 1021 if blocked else 945
    if (rows[start][8] & 255 != 125 or rows[start+2][8] >> 8 != 175 or
            rows[start+28][1:3] != (1040, 944) or rows[start+29][9] >> 16 or
            rows[1100][1] >= 874):
        raise ValueError('Missing clean exit')
    if late and rows[973][ball] >= 1024:
        raise ValueError('Late snowball remained on landing')


def check_interrupted(root):
    for run in range(2561, 2565):
        check_recovery(root, run, 'A')
        with (root/f'wall{run}A.log').open('rb') as log:
            failed = any(b'unmapped' in line.lower() for line in log)
        if not failed:
            raise ValueError('Missing diagnostic error evidence')
    partial = list(TRACE.iter_unpack(path(root, 2564, 'A', 'Pa').read_bytes()))
    if (len(partial) != 880 or partial[-1][0] & 0xffff != 879 or
            partial[876][11:13] == partial[877][11:13] or not seated(partial[879])):
        raise ValueError('Unexpected interrupted approach')
    early = read(root, 2565, 'A')
    if (early[78][11:13] != (1040, 944) or early[810][12] < 960 or
            not seated(early[810]) or early[945][8] & 255 != 125):
        raise ValueError('Unexpected early snowball approach')


def passive(rows):
    previous = changes = 0
    for t, r in enumerate(rows):
        live = r[3] | r[4] << 32
        drawn = r[5] | r[6] << 32
        if drawn & ~live or live.bit_count() != r[7].bit_count():
            raise ValueError('Inconsistent passive actor set')
        if r[13] != 0x407 + drawn.bit_count() + (previous & ~live).bit_count():
            raise ValueError('Unexpected collision count')
        previous = live
        if t:
            for k in (11, 14):
                a, b = rows[t-1][k:k+2], r[k:k+2]
                if a != (0, 0) and b != (0, 0) and a != b:
                    changes += 1
    return changes


def verify(root):
    check_interrupted(root)
    original = list(ROW.iter_unpack(path(root, 2556, 'V', 'Pa').read_bytes()))
    if len(original) != 4200:
        raise ValueError('Missing historical walk')
    for lab in LABS:
        reuse = read(root, 2559, lab)
        regular = read(root, 2560, lab)
        check_entry(regular, lab)
        check_entry(reuse, lab)
        if lab in 'ABCD':
            expected = ((1200, 912), (1208, 912), (1208, 911), (1208, 910.85))[LABS.index(lab)]
            for trace in (reuse, regular):
                if any(abs(x-y) > .001 for x, y in zip(trace[78][11:13], expected)):
                    raise ValueError('Missing approach control')
        if any(player(a) != player(b) for a, b in zip(reuse, regular)):
            raise ValueError(f'Changed player state in {lab}')
        if lab in 'VZ' and any(regular[t][1:3] != original[t][1:3] for t in range(390, 4200)):
            raise ValueError('Historical approach mismatch')
        # R2561-64 A stopped. R2566 A uses an independently stationary ball.
        if lab == 'A':
            for run, ball in ((2566, 14), (2567, 11)):
                rows = read(root, run, lab)
                initial = rows[819][ball:ball+2]
                if (any(x % 32 != 16 for x in initial) or
                        any(r[ball:ball+2] != initial for r in rows[820:880])):
                    raise ValueError('Moving snowball in guarded control')
                check_landing(rows, lab, ball)
        else:
            check_landing(read(root, 2561, lab), lab)
        for run in (2568, 2569):
            rows = read(root, run, lab)
            changes = passive(rows)
            if run == 2569 and lab == 'A':
                if any(r[9] >> 16 for r in rows) or rows[810][1] < 1580:
                    raise ValueError('Unexpected seating on diverted control')
            else:
                check_entry(rows, 'V')
            print(run, lab, changes, 'snowball position changes')
        print(lab, 'matched', len(regular), 'updates and checked landing')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
