"""Validate private EUR WA free-list captures against native heap queries."""
from pathlib import Path
import struct
import sys

from check_walk_turns import KEY, PREFIX, ROW, decode, layout_files, check

HEADER = struct.Struct('<6I')
BLOCK = struct.Struct('<II')


def spans(blob):
    offset = 0
    last = -1
    while offset < len(blob):
        t, mod, size, count, used, header = HEADER.unpack_from(blob, offset)
        offset += HEADER.size
        end = offset + count*BLOCK.size
        if not last < t < 4319 or mod >= 4096 or header or count > 1020 or end > len(blob):
            raise ValueError('Invalid heap snapshot')
        blocks = list(BLOCK.iter_unpack(blob[offset:end]))
        prev = 152
        for start, payload in blocks:
            if start < prev or start % 4 or payload % 4 or start+16+payload > size:
                raise ValueError('Invalid free block')
            prev = start+16+payload
        yield t, (mod, size, used, blocks)
        offset, last = end, t


def available(mod, blocks):
    # ExpHeap selects by unadjusted size among blocks fitting four
    # aligned bytes. Ties keep the first block in list order.
    raw = native = best = 0
    for start, payload in blocks:
        aligned = payload - (-(mod+start+16) % 4096)
        if aligned >= 4:
            best = max(best, aligned)
            if payload > raw:
                native, raw = aligned, payload
    return native, best


def read(root, index, lab, run=2510):
    check(root, run, index, lab)
    folder = root/f'azdense{lab}/user/sdmc/Vapecord'
    history = dict(spans((folder/f'Map{run}.bin').read_bytes()))
    play = [r for r in ROW.iter_unpack((folder/f'Pa{run}.bin').read_bytes()) if r[3] < 4300]
    if len(play) != 4300 or 0 not in history:
        raise ValueError('Incomplete route')
    differences = []
    states = []
    for t, r in enumerate(play):
        if t in history:
            state = history[t]
            mod, size, used, blocks = state
            native, best = available(mod, blocks)
            total = sum(s for _, s in blocks)
        if r[61] != native or (r[62] >> 31 and (r[14] != total or r[15] != total)):
            raise ValueError(f'Heap query mismatch {lab} {t}')
        if best > native:
            differences.append((t, native, best))
        states.append(state)
    return play, states, differences


def free(state):
    return [(x, x+16+s) for x, s in state[3]]


def verify_dip(rows, states):
    def live(t):
        return rows[t][6] | rows[t][8] << 32

    bit = 1 << 11
    if (live(1315) & bit or live(1316) != live(1315) | bit or
            live(1317) != live(1316) or live(2290) != live(2291) | bit or
            live(2291) & bit or live(2291).bit_count() != 7 or
            live(2292) != live(2291) | (1 << 17)):
        raise ValueError('Unexpected actors in D')
    for t in range(1316, 2291):
        if not live(t) & bit:
            raise ValueError('Ornament left before dip')
    regions = ((111184, 171128), (219792, 221412))
    footprint = sum(right-left for left, right in regions)

    def capacity(t):
        return sum(b-a for a, b in free(states[t]))

    # The only new allocation on release is the cushion's first block.
    if (capacity(1315)-capacity(1317) != footprint or
            capacity(2292)-capacity(2291) != footprint-(10148-152)):
        raise ValueError('Unexpected change in allocated bytes')
    for left, right in regions:
        for t in (1315, 2292):
            if not any(a <= left and b >= right for a, b in free(states[t])):
                raise ValueError('Span not free at boundary')
        for t in range(1317, 2292):
            if any(a < right and left < b for a, b in free(states[t])):
                raise ValueError('Unexpected free span during residency')
    if (states[1317][2]-states[1315][2] != 59 or
            states[2291][2]-states[2292][2] != 58 or
            (58724, 269232) not in free(states[2292]) or
            (rows[2291][61], rows[2292][61]) != (89308, 206988)):
        raise ValueError('Unexpected coalescing at D dip')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for index, lab in enumerate('ABCDUVYZ'):
        rows, states, diff = read(root, index, lab)
        if lab == 'D':
            pieces = decode(layout_files(root/'open2269D')[f'{PREFIX}-0.bin'], KEY, 0)[1]
            if pieces[11][0] != 0x309c or pieces[17][0] != 0x2d42:
                raise ValueError('Unexpected fixture')
            verify_dip(rows, states)
        print(lab, 'maximum free blocks', max(len(s[3]) for s in states),
              'alignment differences', len(diff), 'additional fits',
              sum(native < 96000 <= best for _, native, best in diff))
