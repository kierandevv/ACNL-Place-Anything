"""Audit the EUR WA spare model heap across actual room and save transitions."""
import argparse
from itertools import groupby
from pathlib import Path
import struct

from check_fallback_saves import check_files, fingerprint, inventories
from check_mixed_registry import PREFIX, ROW, mask, point, verify_recovery
from check_mixed_tables import tables
from check_obstacle_recovery import phase


def check_save(root, run, label, bits):
    data, files = tables(root, bits)
    layout = bytearray(files[f'{PREFIX}-0.bin'])
    struct.pack_into('<I', layout, 8, 43)
    layout[18+10*21] = 8
    struct.pack_into('<I', layout, 1812, fingerprint(layout[:1812]))
    files[f'{PREFIX}-1.bin'] = bytes(layout)
    post = root/f'mount{run}{label}/post'
    check_files(post, files, inventories(data))


def check_field(rows, bits, pressure, secondary, restored, *, spare=True, length=810, blocked_tv=False):
    if len(rows) < length:
        raise ValueError('Incomplete field visit')
    expected = bits * 0x555555555555
    seen = 0
    for t, r in enumerate(rows[:length]):
        if r[3] & 65535 != t or r[2] or r[15] or r[29]:
            raise ValueError(f'Actor or timeline mismatch at {t}')
        if t < 110:
            continue
        live, actors, drawn, on, shade, ready = [mask(r, k) for k in (10, 17, 19, 21, 23, 25)]
        if (live != actors or live.bit_count() != r[12].bit_count()
                or (ready | drawn) & ~live or live >> 48):
            raise ValueError(f'Actor mismatch at {t}')
        if (r[27:29] != (pressure*1024, secondary*1024) or r[53] != 760*1024
                or r[50] < 128*1024 or r[54] < 384*1024 or bool(r[59]) != spare
                or bool(r[60] & 1) != spare):
            raise ValueError(f'Heap state at {t}')
        lamps = ready & 0x595959595959
        if lamps & ((on ^ expected) | (shade ^ expected)):
            raise ValueError(f'Incorrect lighting at {t}')
        for i in range(6):
            child = 1 << (8*i+3)
            if live & child and not live & (child >> 1):
                raise ValueError(f'Orphaned lamp at {t}')
            if ready & child:
                parent, slot = divmod(r[32+i], 65536)
                if not 1 <= parent <= 38 or slot != parent-1 or point(r, 38+i)[0] != 136:
                    raise ValueError(f'Attachment mismatch at {t}')
                seen |= 1 << i
        if r[48] != (2 if not blocked_tv and (restored or t >= 565) else 0):
            raise ValueError(f'Incorrect saved TV power at {t}')
        if not blocked_tv and 710 <= t < 810 and not ready & on & drawn & (1 << 21):
            raise ValueError(f'Unpowered TV at {t}')
    return seen


def check_walk(visit, north, *, experiment=False, baseline=False, legs=4):
    # Preserve the failing measurements alongside the integrated results.
    route = visit[:420*legs]
    if len(route) != 420*legs or point(route[0], 5) != (1328, 112, 1040):
        raise ValueError('Incomplete walk from the saved position')
    for leg, r in enumerate(route[390::420]):
        if abs(point(r, 5)[2] - (720 if (north+leg) % 2 else 1376)) > 4:
            raise ValueError('Missed endpoint')
    if any(r[3] != 65536+t or r[48] != 2 or r[15] or r[29]
           for t, r in enumerate(route)):
        raise ValueError('Interrupted walk or lost TV power')
    obstacles = sorted({r[61] for r in route if r[61]})
    result = phase(route)
    if experiment:
        return result, obstacles, route[-1][12].bit_count()
    missing = [t for t, r in enumerate(route) if not mask(r, 19) & mask(r, 25) & (1 << 21)]
    expected = (13, 51, 26, 15) if baseline and north else (31, 0, 0, 0)
    if (result != expected or route[-1][12].bit_count() != 32 or obstacles
            or (legs == 10 and any(r[12].bit_count() != 32 for r in route[390::420]))
            or missing != (list(range(1090, 1105)) if baseline and north else [])):
        raise ValueError(f'Changed streaming baseline {result}')


def check_jump(visit, run, label, bits):
    north = bool(bits % 2) ^ (run in (4264, 4266, 4270))
    for t, x, z in ((0, 1328, 1376 if north else 720),
                    (390, 1328, 720 if north else 1376),
                    (420, 1296, 1039), (670, 1328, 1040)):
        px, _, pz = point(visit[t], 5)
        if abs(px-x) > 4 or abs(pz-z) > 4:
            raise ValueError(f'Jump position at {t}')
    if run in (4216, 4218, 4248, 4250, 4264, 4266, 4270):
        initial, later = phase(visit[:110]), phase(visit[110:810])
        # A better initial fill can still fail during the crossing.
        print('Jump', run, label, 'north' if north else 'south', initial, later)
        if (run, label) == (4266, 'Z'):
            pair = 3 << 34
            if (initial != (19, 83, 12, 0) or later != (17, 41, 20, 17)
                    or visit[0][61] != 547
                    or next(i for i, r in enumerate(visit) if mask(r, 25) & pair == pair) != 155):
                raise ValueError('Changed visitor interruption')
            return
        if (initial[0] < 30 or initial[1] >= 124 or any(initial[2:])
                or any(r[61] for r in visit[:810])):
            raise ValueError('Changed jump entry or obstruction')
        if north and later not in ((31, 0, 0, 0), (18, 101, 15, 16)):
            raise ValueError('Changed northbound crossing')
        if not north and later not in ((31, 0, 0, 0), (30, 0, 1, 0)):
            raise ValueError('Changed southbound crossing')
        return
    expected = (18, 101, 15, 16) if north else (20, 32, 12, 11)
    obstacles = set()
    if run == 3880 and label == 'A':
        expected = (31, 0, 0, 0)
    if run == 4056 and label == 'A':
        expected = (20, 478, 12, 10)
        obstacles = {281}
    if run in (4136, 4138) and not north:
        expected = (30, 0, 1, 0)
    if (phase(visit[110:810]) != expected
            or {r[61] for r in visit[:810] if r[61]} != obstacles):
        raise ValueError(f'Unexpected jump measurements R{run} {label}')


def check_north(trace, visit, run, label):
    for t, x, z in ((0, 1328, 1376), (390, 1328, 720), (420, 1296, 1039), (670, 1328, 1040)):
        px, _, pz = point(visit[t], 5)
        if abs(px-x) > 4 or abs(pz-z) > 4:
            raise ValueError(f'Wrong northbound position at {t}')
    result = phase(visit[110:810])
    if any(r[61] for r in visit[:810]):
        raise ValueError('Unexpected obstruction on northbound route')
    # Diagnostic free-list probes count free bytes and the second
    # largest page-aligned opening separately from the native maximum.
    if (visit[0][30] not in (176860, 176988) or visit[0][51] != 174808
            or visit[182][30] < visit[182][51]+visit[182][31]):
        raise ValueError('Unexpected opening on return')
    if run in (4328, 4330, 4344, 4346, 4360, 4362, 4364, 4366):
        preload = [r for r in trace if r[3] == 0xffffffff and r[30] and r[57] and r[1] > 2900]
        if (len(preload) != (226 if run in (4344, 4364) and label == 'C' else 225)
                or preload[-1][1]+1 != visit[0][1] or preload[-1][30:32] != visit[0][30:32]
                or any(b[12].bit_count() - a[12].bit_count() > 1
                       for a, b in zip(preload, preload[1:]))):
            raise ValueError('Changed preload schedule')
        if run == 4344 and label in 'AB':
            early = [r[30] for r in preload[90:93]]
            if early != ([740508, 711496, 682312] if label == 'A' else [724040, 709192, 682440]):
                raise ValueError('Changed primary layout at third actor')
    if run in (4364, 4366) and label in 'BV' and visit[0][30] != 176988:
        raise ValueError('Alternate primary layout missing from integrated repeat')
    if run >= 4344:
        order = [(r[56] >> 8) & 255 for r in visit[140:210]
                 if r[56] and not r[56] & 255]
        if order != [15, 14, 13, 12, 10, 11, 9, 8, 7, 6, 5, 4, 2, 3, 1, 0]:
            raise ValueError(f'Changed far row selection {order}')
    expected = (18, 71, 14, 6) if (run, label) == (4280, 'D') else (31, 0, 0, 0)
    if result != expected:
        raise ValueError(f'Unexpected crossing R{run} {label} {result}')


def check(root, run, label, bits):
    mode = 4 if run in (4076, 4270, 4364, 4366) else (run-3876) % 16
    blocked_tv = (run, label) == (4072, "C")
    house = 8 <= mode < 12
    cold = bool(run & 1)
    continuing = not cold and 4 <= mode < 8
    path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
    trace = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [room for room, _ in groupby(trace, key=lambda r: r[2])]
    expected_rooms = [94, 99, 0]
    if house:
        expected_rooms += [3, 0, 3, 0]
    elif not cold:
        expected_rooms += [96, 0 if continuing else 94]
    long_walk = run in (4072, 4074, 4076, 4088, 4090)
    samples = 3000 if cold else 7400 if house else 5600 if continuing else 4800
    if long_walk:
        samples = 8000
    if (rooms != expected_rooms or len(trace) != samples
            or any(r[:2] != (bits+4, t) for t, r in enumerate(trace))):
        raise ValueError(f'{path} interrupted route {rooms}')
    log = (root/f'wall{run}{label}.log').read_bytes().lower()
    if b'unmapped' in log or b'exception type:' in log:
        raise ValueError(f'{path} game error')
    if house or blocked_tv:
        seed = root/('tables2926'+'UVYZ'[bits])
        verify_recovery(root, run, label, seed, *tables(root, bits))
    else:
        check_save(root, run, label, bits)
    if cold:
        source = 3882 if run == 3899 else run-1
        saved = root/f'mount{source}{label}/post'
        reopened = root/f'mount{run}{label}/post'
        check_save(root, source, label, bits)
        for slot in (0, 1):
            name = f'{PREFIX}-{slot}.bin'
            if (saved/name).read_bytes() != (reopened/name).read_bytes():
                raise ValueError(f'{path} changed {name} on restart')
        # Startup after quitting refreshes the first player checksum.
        # check_save authenticates each journal against its own town.
        before, after = [(folder/'garden_plus.dat').read_bytes() for folder in (saved, reopened)]
        changed = [(i, before[i], after[i]) for i in range(0xa4, 0x6c28)
                   if before[i] != after[i]]
        if changed != ([(0x57aa, 0xe4, 0xe6)] if mode < 4 else []):
            raise ValueError(f'{path} unexpected player change on restart')
    visits = [list(group) for _, group in groupby(
        (r for r in trace if r[3] != 0xffffffff), key=lambda r: r[3] >> 16)]
    if len(visits) != 1 + 2*house + continuing:
        raise ValueError(f'{path} missing field visits')
    for index, visit in enumerate(visits):
        if visit[0][3] != index << 16:
            raise ValueError(f'{path} wrong field visit number')
        pressure, secondary = (180, 204) if run % 4 >= 2 else (176, 208)
        seen = check_field(visit, bits, pressure, secondary, cold or index > 0,
                           length=4200 if long_walk and index else 810, blocked_tv=blocked_tv)
        if (run, label) == (3883, 'Y'):
            if (seen != 47 or visit[149][61] != 291
                    or any(mask(r, 10) & (3 << 34) for r in visit)):
                raise ValueError('Expected snowball on table 34')
        elif seen != 63:
            raise ValueError(f'{path} missed a table lamp on visit {index}')
        taps = [r[3] & 65535 for r in visit[:810] if r[4] & 1]
        if taps != ([] if cold or index else list(range(560, 564))):
            raise ValueError(f'{path} wrong TV switch sequence')
    if run in (4280, 4282, 4296, 4298, 4328, 4330, 4344, 4346, 4360, 4362, 4364, 4366):
        check_north(trace, visits[1], run, label)
    if run in (3880, 3882, 4056, 4058, 4136, 4138,
               4216, 4218, 4248, 4250, 4264, 4266, 4270):
        check_jump(visits[1], run, label, bits)
    if blocked_tv:
        # The TV was absent during A. The unmodified generation 42
        # layout and both inventory stores must survive the save.
        route = visits[1][:4200]
        missing = [i for i, r in enumerate(route) if not mask(r, 25) & (1 << 21)]
        if (any(mask(r, 10) & (1 << 21) for r in visits[0][560:565])
                or [i for i, r in enumerate(route) if r[61] == 278] != [0, 499]
                or missing != [*range(911), *range(1065, 1091)]
                or phase(route) != (19, 180, 31, 937)):
            raise ValueError('Unexpected blocked TV return')
    elif long_walk:
        check_walk(visits[1], bool(bits % 2) ^ (run >= 4088), legs=10)
    if (run, label) == (4026, 'Y'):
        # A person was present on entry. Leg two missed the endpoint,
        # so verify this observation independently of the clear repeat.
        route = visits[1][:1680]
        if (len(route) != 1680 or route[0][61] != 521
                or round(point(route[810], 5)[2]) != 1369
                or phase(route) != (31, 0, 0, 0)):
            raise ValueError('Changed interrupted return')
    elif run in (3896, 3898, 3912, 3914, 4008, 4010, 4024, 4026, 4042):
        reverse = run in (3912, 3914, 4024, 4026, 4042)
        check_walk(visits[1], bool(bits % 2) ^ reverse, baseline=run < 4008)
    exits = 2 if house else 0 if cold else 1
    if trace[-1][45] != exits:
        raise ValueError(f'{path} missed teardown')
    for i in range(1, exits+1):
        r = next(r for r in trace if r[45] == i)
        if (r[46], r[47], r[49], r[55]) != (0x010101, 7, 1, 102400):
            raise ValueError(f'{path} owner or allocation count mismatch')
    if house and any(r[12].bit_count() < 31 or r[56] & 255 == 53
                     for visit in visits for r in visit[110:810]):
        raise ValueError(f'{path} regression on house return')
    print(run, label, rooms, len(visits), exits)


def rollback(root, run, label, bits):
    seed = root/('tables2926'+'UVYZ'[bits])
    verify_recovery(root, run, label, seed, *tables(root, bits))
    path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
    trace = list(ROW.iter_unpack(path.read_bytes()))
    log = (root/f'wall{run}{label}.log').read_bytes().lower()
    if (len(trace) != 3000 or b'unmapped' in log or b'exception type:' in log
            or [room for room, _ in groupby(trace, key=lambda r: r[2])] != [94, 99, 0]
            or any(r[:2] != (bits+4, t) for t, r in enumerate(trace))):
        raise ValueError(f'{path} interrupted rollback')
    field = [r for r in trace if r[3] != 0xffffffff]
    pressure, secondary = (180, 204) if run % 4 else (176, 208)
    if check_field(field, bits, pressure, secondary, False, spare=False) != 63:
        raise ValueError(f'{path} missing lamp after rollback')
    declined = next(r[3] for r in field if r[14])
    normal = next(r[3] for r in field if r[28])
    start = 363680 if run % 4 else 367776
    expected = (189748, 154784) if label == 'C' else (154784, 103732)
    if ((declined, normal) != ((31, 84) if bits % 2 else (19, 88))
            or field[declined-1][50] != start or field[declined][50] != start
            or any(r[45] != 1 or r[46:48] != expected or r[49] != start or r[14] != 1
                   or r[59] or r[60] for r in field[declined:])):
        raise ValueError(f'{path} incomplete or repeated rollback')
    print(run, label, declined, normal, start)


def experiment_walks(root, first):
    # A diagnostic sweep can fail mid-walk. Report those measurements
    # separately from the strict reference routes and the save audit.
    for i, label in enumerate('ABCDUVYZ'):
        run = first + 2*(i//4)
        check_save(root, run, label, i % 4)
        path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
        trace = list(ROW.iter_unpack(path.read_bytes()))
        rooms = [room for room, _ in groupby(trace, key=lambda r: r[2])]
        log = (root/f'wall{run}{label}.log').read_bytes().lower()
        if (len(trace) != 5600 or rooms != [94, 99, 0, 96, 0]
                or b'unmapped' in log or b'exception type:' in log
                or any(r[:2] != (4+i % 4, t) for t, r in enumerate(trace))):
            raise ValueError(f'{path} interrupted experiment')
        visit = [r for r in trace if r[3] >> 16 == 1]
        if any(r[28] != (208 if i < 4 else 204)*1024 or not (r[60] & 1)
               for r in visit[:1680]):
            raise ValueError(f'{path} changed model pools')
        print(run, label, *check_walk(visit, True, experiment=True))


def main(root):
    check(root, 3899, 'Y', 2)
    for run in (3888, 3890):
        for bits, label in enumerate('UVYZ' if run % 4 else 'ABCD'):
            rollback(root, run, label, bits)
    for run in (3876, 3878, 3877, 3879, 3880, 3882, 3881, 3883, 3884, 3886,
                3896, 3898, 3912, 3914, 4008, 4010, 4024, 4026,
                4056, 4058, 4072, 4074, 4136, 4138,
                4216, 4218, 4248, 4250, 4264, 4266,
                4280, 4282, 4296, 4298, 4328, 4330, 4344, 4346, 4360, 4362, 4364, 4366):
        for bits, label in enumerate('UVYZ' if run % 4 >= 2 else 'ABCD'):
            check(root, run, label, bits)
    check(root, 4042, "Y", 2)
    check(root, 4076, "C", 2)
    check(root, 4270, 'Z', 3)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--experiment', type=int, help='First run of a north-first sweep')
    args = parser.parse_args()
    if args.experiment:
        experiment_walks(args.root, args.experiment)
    else:
        main(args.root)
