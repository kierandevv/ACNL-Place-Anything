"""Check 48 mixed furniture records including remakes and loaded ranch tables."""
import argparse
from itertools import groupby
from pathlib import Path
import struct

from check_fallback_saves import check_files, fingerprint, inventories
from check_mixed_registry import PREFIX, ROW, crc32c, mask, mixed, point, seal, verify_recovery


def tables(root, bits):
    data, files = mixed(root, bits)
    data = bytearray(data)
    for slot in range(2):
        key = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[key])
        for group in range(6):
            items = ((0x04012a28, 0x08022a28)[group%2], 0x2d42, 0x29f0, 0x2c7e)
            for column, item in enumerate(items):
                k = group*8+column
                x = (39, 40, 42, 43)[column]
                z = 21+4*group
                power = (8 if bits & (1 << (column%2)) else 4) if column in (0, 3) else 0
                # The previous record is this child's parent. Its one-based index is k.
                child = column == 3
                struct.pack_into('<I', data, 0x9390+4*k, item)
                struct.pack_into('<I6B', layout, 12+10*k, item, x+128*child, z+child,
                                 power, k%16, k, k if child else 112)
        files[key] = layout
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    return seal(data, files)


def visibility(root, run, lab, ffmpeg):
    from check_screen_turns import marked_frames

    movie = root/f'azdense{lab}/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (5669, 6512)):
        # The top-right crop contains the orange support and dark desk light.
        area = frame[:31, 263:314].astype(int)
        orange = ((area[:, :, 0]-area[:, :, 2] > 45) & (area[:, :, 0] > 120)).sum()
        dark = (area.max(axis=2) < 120).sum()
        if run == 2928:
            if orange or dark:
                raise ValueError(f'{movie} did not reproduce the missing table at {t}')
        elif orange < 200 or dark < 350:
            raise ValueError(f'{movie} table or desk light missing at {t}')


def check(root, run, bits, ffmpeg):
    lab = ('UVYZ' if run in (2928, 2932, 2933) else 'ABCD')[bits]
    seed = root/('tables2926'+'UVYZ'[bits])
    data, files = tables(root, bits)
    if run in (2932, 2933):
        layout = bytearray(files[f'{PREFIX}-0.bin'])
        struct.pack_into('<I', layout, 8, 43)
        layout[18+10*21] = 8
        struct.pack_into('<I', layout, 1812, fingerprint(layout[:1812]))
        files[f'{PREFIX}-1.bin'] = bytes(layout)
        check_files(root/f'mount{run}{lab}/post', files, inventories(data))
    else:
        verify_recovery(root, run, lab, seed, data, files)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    raw = list(ROW.iter_unpack(path.read_bytes()))
    route = [room for room, _ in groupby(raw, key=lambda r: r[2])]
    if route != ([94, 99, 0, 96, 94] if run == 2932 else [94, 99, 0]):
        raise ValueError(f'{path} wrong save route {route}')
    end = 3101 if run == 2932 else 6720
    rows = [r for r in raw if r[3] < end]
    if ([r[3] for r in rows] != list(range(end))
            or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower()):
        raise ValueError(f'{path} incomplete or invalid trace')
    if run == 2933 and any(r[4] & 1 for r in rows):
        raise ValueError(f'{path} unexpected switch input')
    expected = bits*0x555555555555
    seen, links, gaps, tv_absent = 0, 0, 0, 0
    for t in range(100, end):
        r = rows[t]
        live, actors, drawn, on, shade, ready = [mask(r, k) for k in (10, 17, 19, 21, 23, 25)]
        if (r[15] or r[29] or live != actors or live.bit_count() != r[12].bit_count()
                or (ready | drawn) & ~live or live >> 48 or r[27:29] != (148*1024, 240*1024)):
            raise ValueError(f'{path} actor, full item word or memory mismatch at {t}')
        lamps = ready & 0x595959595959
        if lamps & ((on ^ expected) | (shade ^ expected)):
            raise ValueError(f'{path} power or shade at {t}')
        for i in range(6):
            child = 1 << (8*i+3)
            if live & child and not live & (child >> 1):
                raise ValueError(f'{path} orphaned desk light at {t}, table {i}')
            if not ready & child:
                continue
            packed = r[32+i]
            parent = packed >> 16
            if (not 1 <= parent <= 38
                    or (packed & 65535) != parent-1 or point(r, 38+i)[0] != 136):
                raise ValueError(f'{path} wrong link or height at {t}, table {i}')
            links += 1
        if r[48] != (2 if run == 2933 or t >= 565 else 0):
            raise ValueError(f'{path} incorrect saved power at {t}')
        if run in (2932, 2933) and 710 <= t < 2520:
            if live.bit_count() != 32 or not ready & on & drawn & (1 << 21):
                raise ValueError(f'{path} missing powered TV or actor at {t}')
        if t < 2520 or run == 2932:
            continue
        seen |= drawn & ready
        x, _, z = point(r, 5)
        south = (bits+(t-2520)//420)%2 == 0
        if int(x//32) != 41 or (t%420 == 390 and not (z >= 1366 if south else z <= 730)):
            raise ValueError(f'{path} interrupted walk at {t}')
        if not ready & drawn & (1 << 21):
            tv_absent += 1
        if ready & (1 << 21) and not on & (1 << 21):
            raise ValueError(f'{path} TV power state at {t}')
        for k in range(48):
            row = 21+2*(k//4)+(k%8 == 3)
            if abs(int(z//32)-row) <= 3 and not drawn & (1 << k):
                gaps += 1
    if run == 2932:
        print(run, lab, 'saved', links)
        return
    walk = rows[2520:]
    if run == 2933:
        original = root/f"azdense{'ABCD'[bits]}/user/sdmc/Vapecord/Pa2926.bin"
        baseline = (r for r in ROW.iter_unpack(original.read_bytes()) if 2520 <= r[3] < 6720)
        for a, b in zip(baseline, walk, strict=True):
            if (a[3] != b[3] or a[5:8] != b[5:8] or a[10:12] != b[10:12]
                    or a[17:27] != b[17:27] or a[32:44] != b[32:44] or a[56] != b[56]):
                raise ValueError(f'{path} changed walk after restart at {b[3]}')
    counts = [r[12].bit_count() for r in walk]
    metrics = (min(counts), counts[390::420].count(32), gaps, tv_absent,
               sum((r[56] & 255) == 53 for r in walk))
    # The two rejected policies are negative controls, including their observed gaps.
    if run == 2928:
        expected_walk = ((14, 5, 127, 16, 181), (14, 6, 187, 401, 141),
                         (14, 5, 133, 15, 184), (14, 6, 187, 401, 141))[bits]
    elif run == 2930:
        expected_walk = (31, 10, 0, 0, 0) if bits%2 else (24, 10, 0, 0, 25)
    else:
        expected_walk = (30, 10, 0, 0, 1) if bits%2 else (31, 10, 0, 0, 0)
    print(run, lab, links, metrics, min(r[12].bit_count() for r in rows[420:710]))
    if seen.bit_count() != 48 or metrics != expected_walk:
        raise ValueError(f'{path} unexpected walk results')
    if ffmpeg and run in (2926, 2928) and bits%2 == 0:
        visibility(root, run, lab, ffmpeg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for index in range(4):
        for trial in (2926, 2928, 2930, 2932, 2933):
            check(args.root, trial, index, args.ffmpeg)
