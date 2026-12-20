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

    morning = run in (2900, 2914, 2916, 2922, 2924)
    start = (8, 30, 0) if morning else (9, 0, 0)
    previous = (8, 29, 59) if morning else (8, 59, 59)
    t = next((i for i, r in enumerate(scene) if clock(r) == start), None)
    if t is None or not 1050 <= t <= 2750 or clock(scene[t-1]) != previous:
        raise ValueError(f'Unexpected clock at R{run} {lab}')
    if any(mask(r, 10).bit_count() != 32 for r in scene[t-60:t+351]):
        raise ValueError(f'Missing actors around R{run} {lab} broadcast')
    before, after = scene[t-1][50], scene[t][50]
    if morning:
        # The probe records the NextTV child address when present in the last 16 allocations.
        first = next((r[3] for r in scene if r[54] >= 0x14000000), None)
        if run in (2914, 2916) and (first != 568 or before != after):
            raise ValueError(f'Unexpected programme allocation R{run} {lab}')
        if run in (2922, 2924):
            moved = lab in 'VY'
            if first != (t if moved else 568) or before-after != (20480 if moved else 0):
                raise ValueError(f'Unexpected programme allocation R{run} {lab}')
        if run == 2900 and (first != (t if lab in 'AD' else 568)
                            or before-after != (20480 if lab in 'AD' else 0)):
            raise ValueError(f'Unexpected NextTV allocation in {lab}')
    elif before != after:
        raise ValueError(f'Unexpected change at 09:00 in {lab}')
    print(run, lab, 'clock boundary', t, 'stage', before, after)
    if ffmpeg:
        import numpy as np
        from check_screen_turns import marked_frames

        movie = root/f'azdense{lab}/turn{run}.mkv'
        targets = [t+s for s in (-60, -5, 5, 60, 350)]
        if run in (2915, 2917, 2923, 2925):
            targets.insert(0, t-350)
        frames = dict(marked_frames(movie, ffmpeg, targets))
        # Common screen interior across the four camera positions.
        panel = np.array([frames[i][157:180, 155:194] for i in targets], dtype=int)
        delta = np.abs(np.diff(panel, axis=0)).mean(axis=(1, 2, 3))
        print('screen differences', delta.round(2))
        # The nature sequence can change frames on either side of 09:00.
        # Require movement twice across the longer cold-boot recording.
        if morning:
            playing = delta[1] > 40 and delta[3] > 30
        elif run == 2901:
            playing = delta[1] < 3 and max(delta[:3]) > 40 and delta[3] > 30
        else:
            playing = sum(delta > 30) >= 2 and max(delta[2:]) > 30
        if not playing:
            raise ValueError(f'No clear picture change in {movie}')


def check(root, bits, ffmpeg):
    data, files = mixed(root, bits)
    inv = inventories(data)
    target = bytearray(files[f'{PREFIX}-0.bin'])
    struct.pack_into('<I', target, 8, 43)
    target[18+10*21] = 8  # TV at (40,31), power state two
    struct.pack_into('<I', target, len(target)-4, fingerprint(target[:-4]))
    files[f'{PREFIX}-1.bin'] = bytes(target)
    for run in (2898, 2899, 2900, 2901, 2914, 2915, 2916, 2917, 2922, 2923, 2924, 2925):
        lab = ('UVYZ' if run in (2916, 2917, 2924, 2925) else 'ABCD')[bits]
        post = root/f'mount{run}{lab}/post'
        check_files(post, files, inv)
        path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(path.read_bytes()))
        rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
        saving = run % 2 == 0
        resume = run in (2898, 2914, 2922)
        route = [94, 99, 0]
        if saving:
            route.extend([96, 0 if resume else 94])
        if rooms != route:
            raise ValueError(f'{path} unexpected rooms {rooms}')
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError(f'{path} unmapped memory access')
        for visit in range(2 if resume else 1):
            scene = [r for r in rows if r[3] >> 16 == visit]
            end = 2000 if run == 2898 or visit else 3101
            if len(scene) < end or any(r[3] != (visit << 16)+i for i, r in enumerate(scene)):
                raise ValueError(f'{path} incomplete visit {visit}')
            if saving and not visit and (scene[560][48] != 0 or scene[565][48] != 2):
                raise ValueError(f'{path} missing switch')
            if run >= 2914:
                if saving and not visit and (len(scene) <= 3311 or scene[3100][4] != 8
                        or scene[3270][4] != (128 if resume else 0) or scene[3308][4] != 1):
                    raise ValueError(f'{path} missing save selection')
                if not saving and any(r[4] & 1 for r in scene):
                    raise ValueError(f'{path} unexpected cold switch input')
            if run >= 2922:
                for r in scene[420:710]:
                    if r[12].bit_count() < 31 or (r[56] & 255) == 53:
                        raise ValueError(f'{path} unexpected jump pressure at {r[3]}')
            counts = set()
            for r in scene[700:end]:
                live = mask(r, 10)
                if (r[15] or r[29] or live != mask(r, 17) or r[48] != 2
                        or r[27:29] != (148*1024, 240*1024)
                        or any(not mask(r, k) & (1 << 21) for k in (10, 19, 21, 25))):
                    raise ValueError(f'{path} invalid TV or registry at {r[3]}')
                if run >= 2914 and r[3] % 65536 >= 710:
                    lamps = mask(r, 25) & 0x5b5b5b5b5b5b
                    expected = bits * 0x555555555555
                    if (r[53] or live.bit_count() != 32
                            or lamps & ((mask(r, 21) ^ expected) | (mask(r, 23) ^ expected))):
                        raise ValueError(f'{path} unexpected routing, count or lamps at {r[3]}')
                counts.add(live.bit_count())
            if run >= 2900 and not visit:
                broadcast(root, run, lab, scene, ffmpeg)
            print(run, lab, visit, 'TV on, active counts', sorted(counts))


if __name__ == '__main__':
    for index in range(4):
        check(Path(sys.argv[1]), index, sys.argv[2] if len(sys.argv) > 2 else None)
