"""Check TV power across Save and Continue and a cold boot under stage pressure."""
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_fallback_saves import PREFIX, check_files, fingerprint, inventories
from check_mixed_registry import ROW, mask, mixed


def check(root, bits, lab):
    data, files = mixed(root, bits)
    inv = inventories(data)
    target = bytearray(files[f'{PREFIX}-0.bin'])
    struct.pack_into('<I', target, 8, 43)
    target[18+10*21] = 8  # TV at (40,31), power state two
    struct.pack_into('<I', target, len(target)-4, fingerprint(target[:-4]))
    files[f'{PREFIX}-1.bin'] = bytes(target)
    for run in (2898, 2899):
        post = root/f'mount{run}{lab}/post'
        check_files(post, files, inv)
        path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(path.read_bytes()))
        rooms = [room for room, _ in groupby(rows, key=lambda r: r[2])]
        saving = run == 2898
        if rooms != ([94, 99, 0, 96, 0] if saving else [94, 99, 0]):
            raise ValueError(f'{path} unexpected rooms {rooms}')
        if b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower():
            raise ValueError(f'{path} unmapped memory access')
        for visit in range(2 if saving else 1):
            scene = [r for r in rows if r[3] >> 16 == visit]
            end = 2000 if saving else 3101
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
            print(run, lab, visit, 'TV on, active counts', sorted(counts))


if __name__ == '__main__':
    for index, label in enumerate('ABCD'):
        check(Path(sys.argv[1]), index, label)
