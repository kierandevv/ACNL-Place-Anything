"""Check the isolated doorway trials against recorded inputs."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_turn_pickup import read


def captures(root, run, ids, count):
    for lab, building in zip('ABCDUVYZ', ids, strict=True):
        path = root / f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = read(path, count)
        if any(r[0] != building for r in rows):
            raise ValueError(f'Wrong building in {path}')
        yield lab, rows


def round_trip(lab, rows, room, sample=189, extra=0):
    entry = rows[sample]
    x, z = entry[5]*32+16, entry[6]*32+64+extra
    if (not entry[3] & 1 or abs(value(entry[11])-x) > 1 or
            abs(value(entry[13])-z) > 18):
        raise ValueError(f'Missed approach in {lab}')
    sequence = [r[2] for i, r in enumerate(rows) if not i or r[2] != rows[i-1][2]]
    if sequence != [0, room, 0]:
        raise ValueError(f'Wrong rooms {sequence} in {lab}')
    exits = [r for r in rows if r[15] == 72]
    if not exits or rows[-1][15] != 6:
        raise ValueError(f'Missing exit or idle in {lab}')
    for r in (exits[0], rows[-1]):
        if abs(value(r[11])-x) > 0.1 or abs(value(r[13])-z) > 0.1:
            raise ValueError(f'Exit off centre in {lab}')


def check_variants(root):
    for lab, rows in captures(root, 1695, range(8, 16), 1000):
        if lab in ('A', 'Y'):
            round_trip(lab, rows, 27 if lab == 'A' else 33)
    variants = (0x51, 0x52, 0x53, 0x55, 0x56, 0x57, 0x4C, 0x4E)
    for lab, rows in captures(root, 1696, variants, 1000):
        if lab in 'DUV':
            round_trip(lab, rows, 2)
        if lab in 'YZ':
            round_trip(lab, rows, 48 if lab == 'Y' else 50)
            if not all(r[8] & 4 and not r[9] & 4 for r in rows[26:28]):
                raise ValueError(f'Expected open cells before fix in {lab}')
    variants = (0x51, 0x52, 0x53, 0x4C, 0x4D, 0x4E, 0x4C, 0x4E)
    for lab, rows in captures(root, 1697, variants, 1000):
        if lab in 'DUVYZ':
            round_trip(lab, rows, rows[0][0]-0x4C+48)
            if any(r[8] & 4 or not r[9] & 4 for r in rows[26:28]):
                raise ValueError(f'Unprotected approach after fix in {lab}')
    variants = (0x51, 0x52, 0x53)*2 + (0x50, 0x50)
    for lab, rows in captures(root, 1698, variants, 1000):
        round_trip(lab, rows, 38, sample=182, extra=0 if lab in 'YZ' else 32)


def check_tents(root):
    visits = 0
    for run in (1701, 1705):
        types = set()
        for lab in 'ABCDUVYZ':
            path = root / f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = read(path, 1000)
            building = rows[0][0]
            if building == 0xFC:
                continue
            if building not in (0x5E, 0x60):
                raise ValueError(f'Unknown event in {lab}')
            for r in rows[26:28]:
                protected = run == 1705
                if bool(r[8] & 4) == protected or bool(r[9] & 4) != protected:
                    raise ValueError(f'Unexpected tent protection in {run}{lab}')
            if rows[28][9] & 4 or not rows[28][8] & 4:
                raise ValueError('Lost usable tile south of tent')
            round_trip(lab, rows, 54 if building == 0x5E else 53, sample=182)
            types.add(building)
            visits += 1
        if types != {0x5E, 0x60}:
            raise ValueError(f'Incomplete event coverage in {run}')
    return visits


def check_campsites(root):
    def trial(run, profile):
        return read(root / f'azdense{profile}/user/sdmc/Vapecord/Pa{run}.bin', 1000)

    # The game generated one visiting camper in twelve date trials.
    for run, profiles in ((1902, 'ABCDUVYZ'), (1903, 'UVYZ')):
        for lab in profiles:
            rows = trial(run, lab)
            if lab == 'A':
                round_trip(lab, rows, 37, sample=182)
                if any(r[0] != 0x5f or not r[8] & 4 or r[9] & 4 for r in rows[26:28]):
                    raise ValueError('Missing original camper entrance conflict')
            elif any(r[0] != 0xc6 or r[2] for r in rows):
                raise ValueError(f'Unexpected camper at R{run}{lab}')

    for lab, anchor in zip('ABCD', ((42, 31), (43, 29), (40, 29), (45, 29)), strict=True):
        for run in (1904, 1905):
            rows = trial(run, lab)
            if any(r[0] != 0x5f or r[5:7] != anchor for r in rows):
                raise ValueError(f'Wrong camper in R{run}{lab}')
            round_trip(lab, rows, 37, sample=182)
            if any(r[8] & 4 or not r[9] & 4 for r in rows[26:28]) or rows[28][9] & 4:
                raise ValueError(f'Wrong camper access in R{run}{lab}')
            if not rows[28][8] & 4:
                raise ValueError(f'Lost open space south of camper in {lab}')
            if run == 1904:
                if any(r[4] for r in rows):
                    raise ValueError('Unexpected control restoration')
                control = rows
            else:
                for a, b in zip(control, rows):
                    if (a[:4] != b[:4] or a[5:11] != b[5:11] or a[12:] != b[12:] or
                            abs(value(a[11])-value(b[11])) > .1):
                        raise ValueError(f'Camper approach or landing changed in {lab}')
                mask = dict(A=0xffffff3f, B=0xffff9f1f, C=0xfffff9f1, D=0x9f1f9fff)[lab]
                if rows[180][4] != mask or any(r[4] != mask for r in rows[500:]):
                    raise ValueError(f'Unexpected camper layout in {lab}')
                if any(r[4] & ~mask for r in rows):
                    raise ValueError(f'Obstructed item restored in {lab}')
        # Same source save, one day later. B and D lost the visitor.
        later = trial(1906, lab)
        occupied = lab in 'AC'
        if any(r[0] != (0x5f if occupied else 0xc6) or r[5:7] != anchor for r in later):
            raise ValueError(f'Unexpected next-day campsite in {lab}')
        if occupied:
            round_trip(lab, later, 37, sample=182)
        else:
            if any(r[2] for r in later) or not later[27][8] & 4 or later[27][9] & 4:
                raise ValueError(f'Empty campsite still reserved in {lab}')
            mask |= 1 << {'B': 7, 'D': 23}[lab]
        if any(r[4] != mask for r in later[500:]):
            raise ValueError(f'Wrong next-day furniture in {lab}')
    print('Camper entrance conflict reproduced, ten protected visits and two cushion returns')


def compare(root):
    tents = check_tents(root)
    check_variants(root)
    blocked = placed = 0
    public = (0x50, 0x54, 0x58)
    for run, buildings in [(1691, (0, 8, 9, 10, 11) + public),
                           (1692, (12, 13, 14, 15, 16) + public),
                           (1700, (0x51, 0x52, 0x53)*2 + (0x50, 0x50))]:
        for lab, rows in captures(root, run, buildings, 1200):
            for offset in (0, 400, 800):
                trial = rows[offset:offset+400]
                r = trial[140]
                protected = offset < 800
                if run == 1700:
                    if r[5:7] != (71, 56 + offset//400):
                        raise ValueError('Wrong town hall test tile')
                    protected = r[6] <= (56 if r[0] == 0x50 else 57)
                    if not protected and (not r[8] or not trial[180][7]):
                        raise ValueError('Lost usable space outside the exit')
                if r[3] != 1 or r[14:] != (32768, 22) or r[9] != protected:
                    raise ValueError(f'Unexpected approach {run}{lab} at {offset}')
                aligned = (value(r[11])//32, value(r[13])//32) == (r[5], r[6]+1)
                if not aligned and (run, lab, offset) != (1691, 'D', 0):
                    raise ValueError('Player moved off target')
                if protected:
                    if r[8] or any(x[7] or x[4] != 0x2A6A for x in trial):
                        raise ValueError('Doorway placement or pocket change')
                    blocked += int(aligned)
                elif trial[180][7]:
                    if trial[180][4] != 0x7FFE or trial[320][3] != 2048:
                        raise ValueError('Missing pocket removal or pickup input')
                    placed += 1
                if trial[-1][7] or trial[-1][4] != 0x2A6A:
                    raise ValueError('Stool missing after trial')
    rooms = {0: 3, 0x50: 38, 0x54: 2, 0x58: 43}
    for lab, rows in captures(root, 1693, (0, 9, 12, 13, 16) + public, 840):
        if any(r[8] & 4 or not r[9] & 4 for r in rows[26:28]):
            raise ValueError(f'Unprotected approach in {lab}')
        last = rows[-1]
        if last[0] in rooms:
            if (rooms[last[0]] not in {r[2] for r in rows} or last[2] or
                    abs(value(last[11])-32*last[5]-16) > 0.1 or
                    abs(value(last[13])-32*last[6]-64) > 0.1):
                raise ValueError(f'Room round trip failed in {lab}')
    if (blocked, placed) != (45, 23):
        raise ValueError(f'Unexpected counts {blocked}, {placed}')
    print(f'{blocked} aligned refusals, {placed} placements with pickup, 24 permanent building returns, {tents} tent returns')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--campsites', action='store_true', help='Check R1902–06 campsite trials')
    args = parser.parse_args()
    if args.campsites:
        check_campsites(args.root)
    else:
        compare(args.root)
