"""Check TV power across both save paths and a cold boot under stage pressure."""
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_fallback_saves import PREFIX, check_files, fingerprint, inventories
from check_mixed_registry import ROW, mask, mixed


def broadcast(root, run, lab, scene, ffmpeg):
    def clock(r):
        return tuple(struct.pack('<3I', *r[45:48])[7:10])

    start = (8, 30, 0) if run == 2900 else (9, 0, 0)
    previous = (8, 29, 59) if run == 2900 else (8, 59, 59)
    t = next((i for i, r in enumerate(scene) if clock(r) == start), None)
    if t is None or not 1050 <= t <= 2750 or clock(scene[t-1]) != previous:
        raise ValueError(f'Unexpected clock at R{run} {lab}')
    if any(mask(r, 10).bit_count() != 32 for r in scene[t-60:t+351]):
        raise ValueError(f'Missing actors around R{run} {lab} broadcast')
    before, after = scene[t-1][50], scene[t][50]
    if run == 2900:
        # The probe records the NextTV child address when present in the last 16 allocations.
        first = next((r[3] for r in scene if r[54] >= 0x14000000), None)
        if first != (t if lab in 'AD' else 568) or before-after != (20480 if lab in 'AD' else 0):
            raise ValueError(f'Unexpected NextTV allocation in {lab}')
    elif before != after:
        raise ValueError(f'Unexpected change at 09:00 in {lab}')
    print(run, lab, 'clock boundary', t, 'stage', before, after)
    if ffmpeg:
        import numpy as np
        from check_screen_turns import marked_frames

        movie = root/f'azdense{lab}/turn{run}.mkv'
        targets = [t+s for s in (-60, -5, 5, 60, 350)]
        frames = dict(marked_frames(movie, ffmpeg, targets))
        # Common screen interior across the four camera positions.
        panel = np.array([frames[i][157:180, 155:194] for i in targets], dtype=int)
        delta = np.abs(np.diff(panel, axis=0)).mean(axis=(1, 2, 3))
        print('screen differences', delta.round(2))
        # The nature programme continues through 09:00. Only 08:30 cuts on the minute.
        cut = delta[1] > 40 if run == 2900 else delta[1] < 3 and max(delta[:3]) > 40
        if not cut or delta[3] < 30:
            raise ValueError(f'No clear picture change in {movie}')


def check(root, bits, lab, ffmpeg):
    data, files = mixed(root, bits)
    inv = inventories(data)
    target = bytearray(files[f'{PREFIX}-0.bin'])
    struct.pack_into('<I', target, 8, 43)
    target[18+10*21] = 8  # TV at (40,31), power state two
    struct.pack_into('<I', target, len(target)-4, fingerprint(target[:-4]))
    files[f'{PREFIX}-1.bin'] = bytes(target)
    for run in (2898, 2899, 2900, 2901):
        post = root/f'mount{run}{lab}/post'
        check_files(post, files, inv)
        path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(path.read_bytes()))
        rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
        saving = run in (2898, 2900)
        route = [94, 99, 0]
        if saving:
            route.extend([96, 0 if run == 2898 else 94])
        if rooms != route:
            raise ValueError(f'{path} unexpected rooms {rooms}')
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError(f'{path} unmapped memory access')
        for visit in range(2 if run == 2898 else 1):
            scene = [r for r in rows if r[3] >> 16 == visit]
            end = 2000 if run == 2898 else 3101
            if len(scene) < end or any(r[3] != (visit << 16)+i for i, r in enumerate(scene)):
                raise ValueError(f'{path} incomplete visit {visit}')
            if saving and not visit and (scene[560][48] != 0 or scene[565][48] != 2):
                raise ValueError(f'{path} missing switch')
            counts = set()
            for r in scene[700:end]:
                live = mask(r, 10)
                if (r[15] or r[29] or live != mask(r, 17) or r[48] != 2
                        or r[27:29] != (148*1024, 240*1024)
                        or any(not mask(r, k) & (1 << 21) for k in (10, 19, 21, 25))):
                    raise ValueError(f'{path} invalid TV or registry at {r[3]}')
                counts.add(live.bit_count())
            if run >= 2900:
                broadcast(root, run, lab, scene, ffmpeg)
            print(run, lab, visit, 'TV on, active counts', sorted(counts))


if __name__ == '__main__':
    for index, label in enumerate('ABCD'):
        check(Path(sys.argv[1]), index, label, sys.argv[2] if len(sys.argv) > 2 else None)
