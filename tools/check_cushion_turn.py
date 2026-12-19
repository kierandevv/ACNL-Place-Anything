"""Check rapid turns between two outdoor cushions in private EUR WA traces."""
from math import hypot
from pathlib import Path
from struct import Struct
import sys

from check_cluster_walk import check_recovery
from check_slot_wait import ROW
from check_snow_route import path

# Update, yaw, action, clip, previous X/Z, two (slot+1, X, Z) tuples,
# nearby villagers, recognized snowballs, nearby snowballs, padding.
CONTACT = Struct('<4IffIffIff4I')
CENTRES = {17: (1200, 880), 18: (1264, 880)}
FIRST = {17: 3560, 18: 3584}


def clearance(row, key):
    x, z = CENTRES[key]
    return hypot(max(abs(row[1]-x)-16, 0), max(abs(row[2]-z)-16, 0))


def read(root, run, lab, omitted=None):
    records = check_recovery(root, run, lab)
    rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
    if len(rows) != 4200 or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
        raise ValueError('Incomplete recording or memory error')
    for key, (x, z) in CENTRES.items():
        if records[key][:3] != (0x2d42, x//32, z//32):
            raise ValueError('Unexpected cushion layout')
        for t in range(3540, 4100):
            row = rows[t]
            if row[0] >> 28 != 1 + ((t-3540)//14 % 2):
                raise ValueError('Reversal input mismatch')
            expected = key != omitted or t < 3554
            if bool(row[3] & (1 << key)) != expected:
                raise ValueError('Unexpected cushion removal')
            if expected and not clearance(row, key) >= 14.9999:
                raise ValueError('Lost cushion clearance')
    return rows


def probe(root, lab):
    base = None
    for run, omitted in ((2667, None), (2668, 17), (2669, 18)):
        rows = read(root, run, lab, omitted)
        contacts = list(CONTACT.iter_unpack(path(root, run, lab, 'Corner').read_bytes()))
        if len(contacts) != 100:
            raise ValueError('Incomplete contact trace')
        for t, c in enumerate(contacts, 3530):
            if c[0] != t or c[4:6] != rows[t-1][1:3] or c[12:15] != (0, 2, 0):
                raise ValueError('Previous position or nearby actor mismatch')
            for key, offset in ((17, 6), (18, 9)):
                slot, x, z = c[offset:offset+3]
                if key == omitted and t >= 3554:
                    if slot:
                        raise ValueError('Retired actor still tracked')
                elif not 1 <= slot <= 32 or (x, z) != CENTRES[key]:
                    raise ValueError('Cushion centre mismatch')
        if omitted is None:
            base, reference = rows, contacts
            continue
        if any(a[1:4] != b[1:4] for a, b in zip(contacts, reference)):
            raise ValueError('Turn angle or action changed')
        first = next((t for t, (a, b) in enumerate(zip(base, rows)) if a[1:3] != b[1:3]), None)
        if (first != FIRST[omitted] or abs(clearance(base[first], omitted)-15) > 0.0001
                or clearance(rows[first], omitted) >= 14.9999):
            raise ValueError('Unexpected first contact')
        print(lab, omitted, first, clearance(base[first], omitted), clearance(rows[first], omitted))


def check(root):
    for lab in 'BV':
        probe(root, lab)
    for run in (2661, 2662, 2665, 2666):
        rows = read(root, run, 'B')
        for row in rows[3560:3568]:
            if abs(hypot(row[1]-1216, row[2]-896)-15) > 0.0001:
                raise ValueError('Corner arc changed')
        print(run, 'B', 'first corner arc and both cushion clearances passed')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
