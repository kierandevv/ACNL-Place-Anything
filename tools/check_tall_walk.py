"""Verify tall model retirements and tabletop rendering in private vertical runs."""
import argparse
from pathlib import Path
import struct

from check_cluster_walk import (KEY, PREFIX, crc32c, fingerprint, layout_files, pos,
                                verify_recovery)
from check_screen_turns import marked_frames
from check_vertical_walk import crossings, horizon, read_trace, vertical


def seal(data, files):
    # Only mutate the two in-memory v5 fixture copies and refresh their
    # pending journal against the matching town and resident stamps.
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        buf = files[name]
        if len(buf) != 1816 or buf[:4] != b'PLA\x05':
            raise ValueError('Expected v5 layout')
        struct.pack_into('<I', buf, 1812, fingerprint(buf[:1812]))
        files[name] = bytes(buf)
    buf = bytearray(files[f'{PREFIX}-0.bin']+data[0xa0:0xa4]+data[0x6c28:0x6c2c])
    files[f'{PREFIX}.pending'] = bytes(buf)+struct.pack('<I', fingerprint(buf))
    return bytes(data), files


def tall(folder):
    data = bytearray((folder/'garden_plus.dat').read_bytes())
    files = layout_files(folder)
    models = {38: 0x29fe, 39: 0x29e0, 46: 0x2a28, 47: 0x2faa}
    for index, model in models.items():
        offset = 0x9390 + 4*index
        if struct.unpack_from('<I', data, offset)[0] != 0x2d42:
            raise ValueError('Expected a reserved cushion')
        struct.pack_into('<I', data, offset, model)
    struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0x6c2c+0x38f4]))
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        buf = bytearray(files[name])
        for index, model in models.items():
            offset = 12 + 10*index
            if buf[offset+8] != index or struct.unpack_from('<I', buf, offset)[0] != 0x2d42:
                raise ValueError('Unexpected layout reservation')
            struct.pack_into('<I', buf, offset, model)
            if index in (46, 47):
                buf[offset+6] |= 8
        files[name] = buf
    return seal(data, files)


def bare(folder):
    data = (folder/'garden_plus.dat').read_bytes()
    files = layout_files(folder)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        buf = bytearray(files[name])
        buf[52:132] = bytes(80)
        files[name] = buf
    return seal(data, files)


def capture(root, run, town, empty=False):
    folder = root/f'north2746{town}'
    data, files = vertical(root/f'open2269{town}', 2746)
    if data != (folder/'garden_plus.dat').read_bytes() or layout_files(folder) != files:
        raise ValueError('Wrong vertical source')
    data, files = tall(folder)
    seed = root/f'tall2757{town}'
    if empty:
        if data != (seed/'garden_plus.dat').read_bytes() or layout_files(seed) != files:
            raise ValueError('Wrong tall source')
        data, files = bare(seed)
        seed = root/f'bare2761{town}'
    records = verify_recovery(root, run, town, seed, data, files, count=40 if empty else 48)
    return records, read_trace(root, run, town)


def tables(root, town, before, after, ffmpeg):
    # Empty only the eight tabletop records. Keep the dresser contents intact.
    empty_run = 2762 if town == 'A' else 2761
    if town == 'A':
        _, interrupted = capture(root, 2761, town, True)
        if pos(interrupted[233]) == pos(after[233]):
            raise ValueError('Expected first empty-table pass to diverge')
    _, empty = capture(root, empty_run, town, True)
    if any(pos(a) != pos(b) for a, b in zip(after, empty, strict=True)):
        raise ValueError(f'Unmatched empty-table route {town}')
    targets = [min(range(i+70, i+310), key=lambda t: abs(pos(after[t])[1]-1140))
               for i in range(0, 4200, 420)]
    for t in targets:
        if (empty[t][12] & 4095 != 15 or empty[t][6] & 0xff0 or
                any(r[t][12] & 4095 != 4095 for r in (before, after))):
            raise ValueError(f'Wrong table contents {town} {t}')
    if not ffmpeg:
        return
    import numpy as np

    def samples(run):
        path = root/f'azdense{town}/turn{run}.mkv'
        return {t: f[:240].astype(int) for t, f in marked_frames(path, ffmpeg, targets)}

    old, new, bare_frames = map(samples, (2757, 2759, empty_run))
    overlaps = []
    for t in targets:
        # Segment both sides against the same frame without devices.
        for x in (0, 320):
            masks = [np.max(abs(frames[t][:, x:x+80]-bare_frames[t][:, x:x+80]), axis=2) > 65
                     for frames in (old, new)]
            pixels = max(m.sum() for m in masks)
            common = (masks[0] & masks[1]).sum()
            if pixels < 1500 or common < pixels*0.85:
                raise ValueError(f'Review table crop {town} {t} {x} {common}/{pixels}')
            overlaps.append(common/pixels)
    print(town, 'Minimum table overlap', min(overlaps))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Also verify the recorded screen edges')
    args = parser.parse_args()
    root = args.root
    for town in 'ABCDVY':
        filmed = town in 'AD'
        run = 2757 if filmed else 2758
        original = capture(root, run, town)
        revised = capture(root, run+2, town)
        before, old, removed = crossings(root, run, town, original)
        after, new, replacements = crossings(root, run+2, town, revised)
        if (any(pos(a) != pos(b) for a, b in zip(before, after, strict=True)) or
                replacements > removed or new[3] > old[3] or new[4] >= old[4]):
            raise ValueError(f'Tall coverage regression {town}')
        if filmed:
            horizon(root, town, before, after, run+2, args.ffmpeg,
                    reference=run, records=original[0])
            tables(root, town, before, after, args.ffmpeg)


if __name__ == '__main__':
    main()
