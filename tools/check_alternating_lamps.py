"""Compare alternating fluorescent switches on isolated EUR WA traces."""
import argparse
from pathlib import Path
import struct

from check_lantern_cluster import cluster, crc32c, seal, PREFIX
from check_paired_lights import fixture, ROW, point, verify_recovery


def dense(root, index):
    data, files = cluster(root, 2 if index < 2 else 3)
    data = bytearray(data)
    for slot, item in ((30, 0x2c7e if index % 2 else 0x2c17), (34, 0x2c7e)):
        struct.pack_into('<I', data, 0x9390+4*slot, item)
        for bank in (0, 1):
            name = f'{PREFIX}-{bank}.bin'
            buf = bytearray(files[name])
            struct.pack_into('<I6B', buf, 12+10*slot, item, 42, 28+int(slot==34),
                             4, slot%16, slot, 112)
            files[name] = buf
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    return seal(data, files)


def sparse(root):
    data, files = dense(root, 0)
    for bank in (0, 1):
        name = f'{PREFIX}-{bank}.bin'
        buf = bytearray(files[name])
        for i in range(180):
            if i not in (30, 34):
                buf[12+10*i:22+10*i] = bytes(10)
        files[name] = buf
    return seal(data, files)


def read(root, run, lab, indoor=False):
    index = 'ABCDUVYZ'.index(lab) % 4
    crowded = not indoor and lab in 'ABCD'
    north = 0x2c7e if index % 2 else 0x2c17
    if crowded:
        data, files = dense(root, index)
        seed = root/('group6163' + 'UVYZ'[index])
    elif lab == 'Y':
        # The original pair failed tile clearance. Use a cleared aisle.
        data, files = sparse(root)
        seed = root/'sparse6173'
        if run in (6171, 6172):
            lab = 'U' if run == 6171 else 'V'
            run = 6173
    else:
        data, files = fixture(root, int(index < 2), (north, 0x2c7e))
        seed = root/('alt6163' + lab)
        if lab == 'Z' and run == 6172:
            run = 6174  # R6172 started in action 15
    verify_recovery(root, run, lab, seed, data, files, count=32 if crowded else 2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 1340]
    if [r[3] for r in rows] != list(range(1340)):
        raise ValueError(f'{run} {lab} incomplete')
    taps = {220 + 140*b + j*period: j % 2 for b, period in enumerate((8, 10, 12, 14, 16, 20, 24, 28))
            for j in range(4)}
    power = [0, int(index < 2 and not crowded)]
    for t in range(190, 1340):
        r = rows[t]
        if t-3 in taps:
            power[taps[t-3]] ^= 1
        if (r[2] != (3 if indoor else 0) or r[20:22] != (0x2c7e, north)
                or r[4] != int(t in taps or t-1 in taps)
                or r[62:] != tuple(power)):
            raise ValueError(f'{run} {lab} actor or input mismatch at {t}')
    return rows


def dark_leaks(rows, trial):
    errors = []
    for t in range(190, 1340):
        if any(round(point(rows[t-1], k)[0], 6) for k in (57, 12)):
            continue
        row = rows[t]
        if ((row[32] and point(row, 36)[0] > 0)
                or (trial and row[18] and point(row, 19)[0] > 0)):
            errors.append(t)
    return errors


def short_ranges(rows, room):
    errors = []
    for t in range(190, 1340):
        row = rows[t]
        gain = sum(round(point(room[t-1], k)[0], 6) for k in (57, 12))
        if row[32] != int(gain > 0):
            raise ValueError(f'Unexpected light state at {t}')
        if point(row, 36)[0] != (100 if gain else 0):
            errors.append(t)
        if gain:
            for k, factor in ((38, .32), (42, .08)):
                if not all(abs(value-factor*gain) <= 1e-5 for value in point(row, k)):
                    raise ValueError(f'Unexpected light colour at {t}')
    return errors


def check(root):
    rooms = {lab: read(root, 6165, lab, True) for lab in 'ABCD'}
    for run in (6171, 6172, 6176):
        trial = run == 6172
        for lab, ref in zip('ABCDUVYZ', 'CDCDABCD'):
            rows = read(root, run, lab)
            count = (24 if trial else 32) if lab in 'ABCD' else 2
            for t in range(190, 1340):
                a, b = rooms[ref][t], rows[t]
                if (b[37] != count or a[9:17] != b[9:17] or a[31] != b[31]
                        or a[55:] != b[55:]):
                    raise ValueError(f'{run} {lab} state mismatch at {t}')
            if lab == 'B':
                # During the second tap neither desk light has emitted yet.
                expected = 1392 if trial else 1296
                if any(point(rows[t], 33)[0] != expected for t in range(231, 239)):
                    raise ValueError(f'{run} dark lamp moved the aisle light')
            if count == 2:
                leaks = dark_leaks(rows, trial)
                if leaks:
                    raise ValueError(f'{run} {lab} light while dark at {leaks[:5]}')
                if not trial:
                    errors = short_ranges(rows, rooms[ref])
                    expected = dict(U=6, V=6, Y=45, Z=48)[lab] if run == 6171 else 0
                    if len(errors) != expected:
                        raise ValueError(f'{run} {lab} radius differences at {errors[:5]}')
                    print(run, lab, 'short radius updates', len(errors))
            print(run, lab, count, 'active, 32 switches and 1150 updates matched')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    check(parser.parse_args().root)
