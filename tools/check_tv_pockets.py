"""Private EUR WA desktop TV Display, power, stage allocation and pickup traces."""
from pathlib import Path
from struct import Struct
import sys

from check_cluster_walk import check_recovery
from check_slot_wait import ROW
from check_snow_route import path
from check_tv_walk import compare, coverage
from check_tv_stage import FURNITURE, SNAPSHOT, holes, relocation

TV, EMPTY = 0x2f28, 0x7ffe
# Pocket 12, TV pocket mask, item, placement, dresser item, Display result,
# player action/event/yaw, actor item/power/state.
POCKET = Struct('<8I')


def verify(root, run, lab, pressure, size):
    records = check_recovery(root, run, lab)
    if any(r[0] == TV for r in records.values()):
        raise ValueError('Unexpected desktop TV')
    rows = list(ROW.iter_unpack(path(root, run, lab, 'Pa').read_bytes()))
    bag = list(POCKET.iter_unpack(path(root, run, lab, 'Pocket').read_bytes()))
    samples = [s for s in SNAPSHOT.iter_unpack(path(root, run, lab, 'Stage').read_bytes()) if s[2]]
    if (len(rows) != 4200 or len(bag) != len(rows)
            or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower()):
        raise ValueError('Incomplete pocket trial')
    changes = [i for i, r in enumerate(rows) if not i or r[12] != rows[i-1][12]]
    if (len(changes) != 4 or changes[:2] != [0, 3] or changes[2] >= (490 if run >= 2684 else 550)
            or not 875 < changes[3] < 2605
            or [s[0] for s in samples] != [0, 3, 6] + [t+d for t in changes[2:] for d in (0, 3)]):
        raise ValueError('Expected pool before pockets and relocation during playback')
    for s in samples:
        holes(s)
        if s[1] != rows[s[0]][12]:
            raise ValueError('Opening changed during sample')
    relocation(samples[4], samples[5])
    if (samples[1][49] != pressure*1024 or samples[3][49] != size*1024
            or samples[3][122] != FURNITURE):
        raise ValueError('Unexpected pool')
    for t, (r, w) in enumerate(zip(rows, bag)):
        flags = r[13]
        if (flags & 0x80060000 or bool(flags & 65536) != (t >= 3)
                or flags >> 22 != (size if t >= changes[2] else 0)):
            raise ValueError('Pressure, link or power mismatch')
        placed = 673 <= t < 2791
        if (2684 <= run <= 2700 or run in (2706, 2707)) and t < 490:
            if w[:6] != (EMPTY, 0, 0, 0, 0, 0) or w[7] or r[4] & 65536:
                raise ValueError('TV appeared before acquisition')
            continue
        mask = (1 << 12) if t < 673 else 0 if placed else (2 if lab in 'AU' else 4)
        if (w[:3] != (TV if t < 673 else EMPTY, mask, TV if placed else 0)
                or w[4:6] != (TV if placed else 0, 10 if t >= 673 else 0)
                or bool(r[4] & 65536) != placed):
            raise ValueError(f'TV inventory or actor mismatch at {t}')
        power = 0 if t < 875 else 2 if t < 2605 else 1
        state = 0 if t < 719 else 1 if t == 719 else 2
        if (w[3] != (0x9f001c1f | power << 16 if placed else 0) or
                w[7] != (TV | (power == 2) << 16 | state << 24 if placed else 0)):
            raise ValueError(f'TV placement or switch mismatch at {t}')
    reserve = min(r[12] for r in rows[3:])
    refusals = sum(r[10] & 255 == 53 for r in rows)
    expected = {(2673, 'Z'): 21, (2674, 'Z'): 21, (2676, 'D'): 20, (2677, 'Z'): 21}
    if 2699 <= run <= 2701 or run in (2706, 2707, 2708):
        if any(r[11] != 748*1024 for r in rows[changes[2]:]):
            raise ValueError('Expected expanded primary')
        if lab == 'D' and run <= 2701:
            if rows[147][10] & 255 != 53:
                raise ValueError('Expected early D model refusal')
            expected[run, lab] = 1
    if refusals != expected.get((run, lab), 0):
        raise ValueError('Unexpected model refusal count')
    minimum = {2672: 126112, 2679: 138400, 2684: 122016, 2685: 126112, 2687: 138400,
               2699: 138400, 2701: 138400, 2707: 138400}
    if reserve != minimum.get(run, 134304):
        raise ValueError('Unexpected stage minimum')
    blocked = {(2684, 'U'): (41, 0, [0x842031, 0x31, 0x842031]),
               (2685, 'A'): (140, 28, [0, 0x10000000, 0])}.get((run, lab))
    if blocked:
        t, key, _ = blocked
        if not rows[t][13] & 255 or rows[t][10] >> 8 & 255 != key:
            raise ValueError('Expected occupied footprint')
    for i, r in enumerate(rows[3330::420]):
        east = (i + 'ADUZ'.index(lab)) % 2 == 0
        target = 0xf0f0e739cfff if east else 0x0f0f18c63335
        if (r[14] | r[15] << 32) ^ target != (blocked[2][i] if blocked else 0):
            raise ValueError('Missing actors after pickup')
    metrics = coverage(rows, records, range(3010, 4200))
    if run in (2678, 2679, 2686, 2687, 2706, 2707, 2708) and (any(metrics[:3]) or metrics[3] != (4 if lab in 'AU' else 2)):
        raise ValueError('Post-pickup walk regression')
    print(run, lab, reserve, refusals, changes[-1], metrics)


def carry(root, run, lab, pressure):
    blocked = (run, lab) == (2681, 'A')
    if blocked:
        check_recovery(root, run, lab)
        before, after = [list(ROW.iter_unpack(path(root, v, lab, 'Pa').read_bytes()))
                         for v in (2653, run)]
        if (len(after) != 4200 or b'unmapped' in (root/'wall2681A.log').read_bytes().lower()
                or any(r[10] & 255 == 53 for r in after)
                or after[20][10] >> 8 & 255 != 43 or not after[20][13] & 255):
            raise ValueError('Unexpected blocked route')
    else:
        _, before, after = compare(root, 2653, run, lab, range(70, 4200))
    pocket = list(POCKET.iter_unpack(path(root, run, lab, 'Pocket').read_bytes()))
    if len(pocket) != 4200 or any(w[:6]+w[7:] != (TV, 4096, 0, 0, 0, 0, 0) for w in pocket):
        raise ValueError('TV left pockets')
    samples = [s for s in SNAPSHOT.iter_unpack(path(root, run, lab, 'Stage').read_bytes()) if s[2]]
    if (len(samples) != 5 or samples[1][49] != pressure*1024 or samples[3][49] != 204*1024
            or any(r[13] & 0x80060000 or r[12] < 128*1024 for r in after[3:])):
        raise ValueError('Unexpected pressure on carry walk')
    for i, (a, b) in enumerate(zip(before[390::420], after[390::420])):
        missing = blocked and i % 2 == 1
        if (a[14] != b[14] or a[15] ^ b[15] != (1 << 11 if missing else 0)
                or missing and not b[13] & 255):
            raise ValueError('Missing furniture at stop')


def normal_walk(root, lab):
    records = check_recovery(root, 2710, lab)
    rows = list(ROW.iter_unpack(path(root, 2710, lab, 'Pa').read_bytes()))
    bag = list(POCKET.iter_unpack(path(root, 2710, lab, 'Pocket').read_bytes()))
    if (len(rows) != 4200 or len(bag) != 4200 or
            b'unmapped' in (root/f'wall2710{lab}.log').read_bytes().lower()):
        raise ValueError('Incomplete normal walk')
    primary = 748 if lab in 'ADUZ' else 744
    for t, (row, w) in enumerate(zip(rows, bag)):
        if (row[13] & 0x80070000 or row[10] & 255 == 53 or
                w[:6]+w[7:] != (TV, 4096, 0, 0, 0, 0, 0)):
            raise ValueError('Unexpected pressure, model failure or pocket change')
        if t >= 3 and (row[11] != primary*1024 or row[12] < 128*1024):
            raise ValueError('Unexpected primary or stage opening')
        if t % 420 == 390:
            east = (t//420 + 'ABCDUVYZ'.index(lab)) % 2 == 0
            target = 0xf0f0e739cfff if east else 0x0f0f18c63335
            if (row[14] | row[15] << 32 != target or row[13] >> 22 != 376
                    or not (row[1] > 1580 if east else row[1] < 900)):
                raise ValueError('Normal endpoint mismatch')
    metrics = coverage(rows, records, range(70, 4200))
    if any(metrics[:3]):
        raise ValueError('Close gap in normal walk')
    print(2710, lab, metrics)


if __name__ == '__main__':
    for trial, pressure, size in ((2672, 176, 216), (2673, 176, 208), (2674, 180, 204),
                                  (2675, 180, 204), (2676, 176, 208), (2677, 176, 208),
                                  (2678, 180, 204), (2679, 176, 204),
                                  (2684, 180, 216), (2685, 176, 216),
                                  (2686, 180, 204), (2687, 176, 204),
                                  (2699, 176, 204), (2700, 180, 204), (2701, 176, 204),
                                  (2706, 180, 204), (2707, 176, 204), (2708, 180, 204)):
        for town in ('DZ' if trial == 2675 else 'ADUZ'):
            verify(Path(sys.argv[1]), trial, town, pressure, size)
    for town in 'ADUZ':
        carry(Path(sys.argv[1]), 2680, town, 180)
        carry(Path(sys.argv[1]), 2681, town, 176)
    carry(Path(sys.argv[1]), 2683, 'A', 176)
    for town in 'ABCDUVYZ':
        normal_walk(Path(sys.argv[1]), town)
