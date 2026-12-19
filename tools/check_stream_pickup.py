"""Check EUR WA single-pool cushion transfers, pickup and cold restart."""
from pathlib import Path
import struct
import sys

from check_cluster_walk import (KEY, PREFIX, ROW, check_buildings, check_town,
                                decode, inventories, layout_files, pending_candidate,
                                pos, resident_key)


def verify(root, n, lab):
    source = root/f'open2269{lab}'
    expected = inventories((source/'garden_plus.dat').read_bytes())
    original = layout_files(source)
    even = f'{PREFIX}-0.bin'
    odd = f'{PREFIX}-1.bin'
    generation, pieces = decode(original[even], KEY, 0)
    shelf = 32 if n % 2 else 39
    pocket = 2 if n % 4 >= 2 else 1
    if generation != 42 or len(pieces) != 48 or pieces.pop(shelf)[0] != 0x2d42:
        raise ValueError('Unexpected fixture')
    for name, index, before, after in [('pockets', pocket, 0x7ffe, 0x2d42),
                                       ('dresser', shelf, 0x2d42, 0x7ffe)]:
        buf = bytearray(expected[f'Player 1 {name}'])
        if struct.unpack_from('<I', buf, index*4)[0] != before:
            raise ValueError('Unexpected inventory')
        struct.pack_into('<I', buf, index*4, after)
        expected[f'Player 1 {name}'] = bytes(buf)

    for run in (2309, 2310, 2311):
        post = root/f'mount{run}{lab}/post'
        data = (post/'garden_plus.dat').read_bytes()
        check_town(data)
        check_buildings(data)
        files = layout_files(post)
        stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
        journal = files[f'{PREFIX}.pending']
        if (resident_key(data, 1) != KEY or inventories(data) != expected
                or files[even] != original[even] or decode(files[odd], KEY, 1) != (43, pieces)
                or files[odd] != journal[:1816]
                or not pending_candidate(journal, KEY, stamp, expected['Player 1 dresser'], 42)):
            raise ValueError(f'Save mismatch R{run} {lab}')
        trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(trace.read_bytes()))
        play = [r for r in rows if r[3] != 0xffffffff]
        cold = run == 2311
        if (len(rows) != 4000 or len(play) < 810 or rows[-1][2] != (0 if cold else 94)
                or any(r[:2] != (n, i) for i, r in enumerate(rows))
                or any(r[2:4] != (0, i) or r[60] >> 28 for i, r in enumerate(play))):
            raise ValueError(f'Invalid trace R{run} {lab}')
        if cold:
            if (pos(play[450])[1] >= 900 or any(shelf+1 in r[16:48] or
                    r[51:54] != (0x7ffe, 0x2d42, 43) for r in play[400:])):
                raise ValueError('Picked cushion still present')
            continue
        if (pos(play[420])[1] != 912 or pos(play[450])[1] != 911
                or play[555][51:53] != (0x2d42, 0x7ffe)
                or any(shelf+1 in r[16:48] or r[51:53] != (0x7ffe, 0x2d42)
                       for r in play[556:810])):
            raise ValueError('Collision or pickup failed')
        motion = [(pos(r), r[48:53]) for r in play[420:615]]
        if run == 2309:
            control = motion
            continue
        t, = [i for i, r in enumerate(play) if r[62] & (1 << 29)
              and (r[62] >> 8 & 255) == shelf]
        slot = play[t][16:48].index(shelf+1)
        if (not 0 < t < 420 or play[t-1][16+slot] != (play[t][62] >> 16 & 255)
                or any(r[16+slot] != shelf+1 for r in play[t:556]) or motion != control):
            raise ValueError('Handoff or player motion mismatch')


if __name__ == '__main__':
    for index, profile in enumerate('ABCDUVYZ'):
        verify(Path(sys.argv[1]), index, profile)
        print(profile, 'pickup and restart verified')
