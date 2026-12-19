"""Verify EUR WA winter corridor controls against the original westbound traces."""
from pathlib import Path
import struct
import sys

from check_cluster_walk import ROW, pos

SNOW = struct.Struct('<4I6f5I3f3I3f')
STEPS = 420
CASES = ((1456, 912, 105), (1360, 912, 130), (1456, 916, 106), (1456, 976, None))


def path(root, run, lab, name):
    return root / f'azdense{lab}/user/sdmc/Vapecord/{name}{run}.bin'


def field(root, run, lab):
    rows = []
    for row in ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()):
        if row[3] != 0xffffffff:
            if row[3] & 0xffff != len(rows):
                raise ValueError('Discontinuous field trace')
            rows.append(row)
            if len(rows) == STEPS:
                return rows
    raise ValueError(f'Incomplete field trace R{run} {lab}')


def validate(rows, samples, furnished, case):
    if len(rows) != STEPS or len(samples) != STEPS:
        raise ValueError('Incomplete winter trace')
    player = [pos(r) for r in rows]
    if player[70] != (1600, 912) or rows[78][9].bit_count() != (32 if furnished else 0):
        raise ValueError('Incorrect start or furniture count')
    for t, (r, s) in enumerate(zip(rows, samples)):
        if s[0] != t or player[t] != (s[4], s[6]):
            raise ValueError(f'Player trace mismatch at {t}')
        west = 70 <= t < 310 and s[4] > 874
        if bool(r[4] & (1 << 29)) != west or s[11] != (0xff6a if west else 0):
            raise ValueError(f'Unexpected stick at {t}')
        if not furnished and r[9]:
            raise ValueError('Furniture in empty control')
        if t >= 78 and (s[12] != samples[78][12] or not s[12] or
                        s[13:15] != (0xc50570, 0xc484b0)):
            raise ValueError('Unexpected snowball actor')
    if case is not None and samples[78][15:18] != (case[0], 112, case[1]):
        raise ValueError('Incorrect snowball placement')
    if case and case[2] is not None:
        offset = abs(samples[250][17] - 912)
        if not (offset < 5 if furnished else offset > 20):
            raise ValueError('Unexpected snowball deflection')
    return player


def verify(root):
    def capture(run, lab, furnished, case=None):
        samples = list(SNOW.iter_unpack(path(root, run, lab, 'Snow').read_bytes()))
        return validate(field(root, run, lab), samples, furnished, case)

    baseline = capture(2530, 'U', False)
    if baseline[390][0] >= 874 or any(z != 912 for x, z in baseline):
        raise ValueError('Obstructed baseline')
    for lab in 'ABCDUVYZ':
        if capture(2530, lab, lab in 'ABCD') != baseline:
            raise ValueError(f'Baseline mismatch {lab}')
    for lab, other, case in zip('ABCD', 'UVYZ', CASES):
        for furnished, first, second in ((True, lab, other), (False, other, lab)):
            route = capture(2531, first, furnished, case)
            # R2532 C stopped before input. Keep its partial capture separate.
            repeat = capture(2533 if second == 'C' else 2532, second, furnished, case)
            if repeat != route:
                raise ValueError(f'Swapped town mismatch {second}')
            delta = next((t for t in range(STEPS) if route[t] != baseline[t]), None)
            slow = furnished and delta is not None
            x = route[390][0]
            if delta != case[2] or not (x > 1000 if slow else x < 874):
                raise ValueError(f'Unexpected crossing {first}')
            if furnished and lab in 'AB':
                run, name = (2527, 'D') if lab == 'A' else (2400, 'V')
                if route != [pos(r) for r in field(root, run, name)]:
                    raise ValueError(f'Historical path mismatch R{run} {name}')
            print(first, second, 'furnished' if furnished else 'empty', delta, route[390])


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
