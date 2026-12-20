"""Verify north–south streaming with transposed 48-piece private fixtures."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import (KEY, PREFIX, ROW, crc32c, decode, distance, fingerprint,
                                layout_files, pos, verify_recovery)
from check_stream_order import devices_match


def vertical(folder, seed):
    """Reconstruct the expected fixture in memory without touching a save."""
    data = bytearray((folder/'garden_plus.dat').read_bytes())
    files = layout_files(folder)
    if seed != 2741:
        for acre in (9, 16):
            struct.pack_into('<H', data, 0x53484 + 2*acre, 0)
    strip = range(17, 40) if seed == 2741 else range(21, 45)
    for x in range(38, 45):
        for z in strip:
            offset = 0x534d8 + 4*((x-16)//16*256 + (z-16)*16 + x%16)
            struct.pack_into('<I', data, offset, 0x7ffe)
    struct.pack_into('<I', data, 0x53424, crc32c(data[0x53428:0x71900]))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        buf = bytearray(files[name])
        if len(decode(buf, KEY, slot)[1]) != 48:
            raise ValueError('Wrong seed')
        for n in range(48):
            offset = 16 + 10*n
            x, z = buf[offset:offset+2]
            # Preserve the tabletop flag and the native reservation and support.
            shift = (-1 if z < 28 else 1) if seed == 2746 and n < 12 else 0
            buf[offset] = (x & 128) | (z+13+shift)
            buf[offset+1] = (x & 127) - (12 if seed == 2741 else 7)
        struct.pack_into('<I', buf, 1812, fingerprint(buf[:1812]))
        files[name] = bytes(buf)
    buf = bytearray(files[f'{PREFIX}-0.bin']+data[0xa0:0xa4]+data[0x6c28:0x6c2c])
    files[f'{PREFIX}.pending'] = bytes(buf)+struct.pack('<I', fingerprint(buf))
    return bytes(data), files


def read(root, run, town, seed=2746):
    data, files = vertical(root/f'open2269{town}', seed)
    records = verify_recovery(root, run, town, root/f'north{seed}{town}', data, files)
    return records, read_trace(root, run, town)


def read_trace(root, run, town):
    mode = 'ABCDUVYZ'.index(town)
    raw = root/f'azdense{town}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(raw.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff][:4200]
    if (len(rows) != 6000 or len(play) != 4200 or
            any(r[:2] != (mode, i) for i, r in enumerate(rows)) or
            any(r[2] or r[3] != t or r[60] >> 31 for t, r in enumerate(play)) or
            b'unmapped' in (root/f'wall{run}{town}.log').read_bytes().lower()):
        raise ValueError(f'Invalid route {run} {town}')
    return play


def crossings(root, run, town, capture=None):
    records, play = capture if capture is not None else read(root, run, town)
    mode = 'ABCDUVYZ'.index(town)
    seen = near = removed = 0
    north = [0]*6
    gaps = [0]*6
    blocked = town == 'U'
    eligible = 4095 ^ (0x31 if blocked else 0)
    previous = play[69][6] | play[69][8] << 32
    for t, r in enumerate(play[70:], 70):
        x, z = pos(r)
        south = (mode+t//420) % 2 == 0
        if int(x//32) != 41 or (t%420 == 390 and not (z >= 1366 if south else z <= 730)):
            raise ValueError(f'Missed path {run} {town} {t}')
        live = r[6] | r[8] << 32
        drawn = r[10] | r[11] << 32
        seen |= drawn
        removed += (previous & ~live).bit_count()
        previous = live
        if (drawn & ~live or live.bit_count() != r[9].bit_count() or
                sum(1 << (n-1) for n in r[16:48] if n) != live or
                r[62] & 255 == 53 or r[63] < 128*1024):
            raise ValueError(f'Active set or memory {run} {town} {t}')
        if 32 <= int(z//32) <= 37:
            near += 1
            if not devices_match(r, eligible, records):
                raise ValueError(f'Table group {run} {town} {t}')
        for i, p in records.items():
            if drawn & (1 << i):
                continue
            d = distance(p, int(x//32), int(z//32))
            if d < 6:
                gaps[d] += 1
                north[d] += int(p[2] < int(z//32))
    if blocked and run == 2753 and play[50+(33-21)*7][61] != 0x2621007f:
        raise ValueError('Expected occupied table footprint at (38,33)')
    if seen != (((1 << 48)-1) ^ (0x31 if blocked else 0)) or not near or any(gaps[:3]):
        raise ValueError(f'Incomplete route {run} {town} {seen:x} {gaps}')
    print(run, town, 'near', near, 'removed', removed, 'gaps', gaps, 'north', north)
    return play, gaps, removed


def notices(root, ffmpeg):
    from check_screen_turns import marked_frames

    baseline = None
    for run, expected in [(2741, [6, 7, 7, 1]), (2743, [1, 2, 2, 1]), (2745, [1, 1, 1, 0])]:
        _, rows = read(root, run, 'U', 2741)
        path = [r[5:14] for r in rows[:501]]
        if baseline is None:
            baseline = path
        if path != baseline:
            raise ValueError(f'Unmatched obstruction R{run}')
        if not ffmpeg:
            continue
        import numpy as np

        def strip(frame, y):
            band = frame[y:y+13, 240:392].astype(float).mean(axis=2)
            return np.diff(band, axis=1).ravel()

        counts = []
        movie = root/f'azdenseU/turn{run}.mkv'
        for t, frame in marked_frames(movie, ffmpeg, [110, 240, 360, 500]):
            if run == 2741 and t == 110:
                template = strip(frame, 213)
            counts.append(sum(1 for i in range(7)
                              if np.corrcoef(template, strip(frame, 213-13*i))[0, 1] > 0.5))
        if counts != expected:
            raise ValueError(f'Dresser notices {run}: {counts}')
        print(run, 'visible notices', counts)


def horizon(root, town, before, after, run, ffmpeg, *, reference=2746, records=None):
    from check_screen_turns import marked_frames

    def starts(rows):
        bit = 1 << 22
        return [t for t in range(70, 4200)
                if rows[t][10] & bit and not rows[t-1][10] & bit]
    original, revised = starts(before), starts(after)
    if len(original) != 5 or any(not 8 <= a-b <= 9 for a, b in zip(original, revised, strict=True)):
        raise ValueError(f'Horizon timing {original} {revised}')
    if not ffmpeg:
        return
    import numpy as np

    # Check the cost of retiring southern pieces earlier. Compare the lower
    # edge on each update where the control still has a fifth-row matrix.
    if records is None:
        seed = root/f'north2746{town}'
        records = decode(layout_files(seed)[f'{PREFIX}-0.bin'], KEY, 0)[1]
    rear = set()
    for t in range(70, 4200):
        a, b = before[t], after[t]
        gone = (a[10] | a[11] << 32) & ~(b[10] | b[11] << 32)
        z = int(pos(a)[1]//32)
        if gone and any(gone & (1 << i) and p[2]-z == 5 for i, p in records.items()):
            rear.add(t)
    if not rear:
        raise ValueError('Expected earlier southern retirement')
    wanted = {t+d for t in original for d in (-2, -1, 0, 1)} | rear
    lower = {}
    peak = 0
    for test in (reference, run):
        values = {}
        for t, frame in marked_frames(root/f'azdense{town}/turn{test}.mkv', ffmpeg, wanted):
            if t in rear:
                if test == reference:
                    lower[t] = frame[172:240].copy()
                else:
                    delta = abs(frame[172:240].astype(int)-lower.pop(t))
                    peak = max(peak, int((delta > 60).any(axis=2).sum()))
            band = frame[25:48, 217:260].astype(int)
            values[t] = int(((band[:, :, 0]-band[:, :, 2] > 15) & (band[:, :, 0] > 180)).sum())
        for t in original:
            change = abs(values[t]-values[t-1])
            if (test == reference and change < 120) or (test == run and change > 60):
                raise ValueError(f'Unexpected horizon change {test} {town} {t} {change}')

    print(town, 'Lower edge samples', len(rear), 'peak changed pixels', peak)
    if lower or peak > 100:
        raise ValueError('Review lower screen edge')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Decode the private HUD and horizon comparisons')
    args = parser.parse_args()
    root = args.root
    notices(root, args.ffmpeg)
    for town in 'ABCDUVYZ':
        filmed = town in 'AD'
        control, ranks, cutoff, trial = (2746, 2749, 2752, 2754) if filmed else (2747, 2750, 2751, 2753)
        before, old, count = crossings(root, control, town)
        if town == 'D':
            # The visitor check delayed record 21 on the first attempt. Keep its
            # recovery check, but compare timing only on the matched replay.
            _, interrupted = read(root, trial, town)
            if (not any(r[60] & 255 and r[62] >> 8 & 255 == 21 for r in interrupted)
                    or any(r[10] & (1 << 21) for r in interrupted)
                    or pos(interrupted[646]) == pos(before[646])):
                raise ValueError('Unexpected interrupted D trial')
            # R2755 accidentally repeated the cutoff-only binary.
            trial = 2756
        for run in (ranks, cutoff, trial):
            after, gaps, removed = crossings(root, run, town)
            if any(pos(a) != pos(b) for a, b in zip(before, after, strict=True)):
                raise ValueError(f'Unmatched positions {run} {town}')
            if run == ranks and town in 'BVZ' and gaps[3] <= old[3]:
                raise ValueError('Expected initial three-tile regression')
            if run == cutoff and removed <= count:
                raise ValueError('Expected extra replacements with unchanged ranking')
        if removed > count or gaps[3] > old[3] or gaps[4] > old[4]:
            raise ValueError(f'Coverage regression {town}: {old} -> {gaps}')
        if filmed:
            horizon(root, town, before, after, trial, args.ffmpeg)


if __name__ == '__main__':
    main()
