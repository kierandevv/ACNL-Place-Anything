"""Compare bell and cradle reach across EUR WA town block boundaries."""
from pathlib import Path
import struct
import sys

from check_layout import fingerprint
from compare_competing import differences, windows
from service_saves import snapshot

# Player cell, side of cradle, first item (0 bell, 1 cradle)
STREAM = {
    'A': (31, 30, 1, 0), 'B': (32, 23, -1, 0),
    'C': (31, 30, 1, 1), 'D': (32, 24, -1, 1),
    'U': (39, 32, 1, 0), 'V': (39, 32, -1, 0),
    'Y': (39, 32, 1, 1), 'Z': (39, 32, -1, 1),
}
COLD = {'U': STREAM['C'], 'V': (32, 24, -1, 0), 'Y': STREAM['Y'], 'Z': STREAM['Z']}


def check_save(root, lab, x, z, direction, first):
    start = root/'start'
    key = fingerprint((start/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    before, inventory, base, _ = snapshot(start, key, 16, 20)
    folder = root/'1765'/lab
    garden, actual, raw, pending = snapshot(folder, key, 17, 22)
    if before == garden or pending[1816:1824] != garden[160:164]+garden[0x6c28:0x6c2c]:
        raise ValueError('Missing native save or stale journal')
    if (folder/f'Outdoor-{key:08X}-0.bin').read_bytes() != base:
        raise ValueError('Replaced fallback')
    payload = bytearray(base[12:-4])
    dresser = bytearray(inventory['Player 1 dresser'])
    pieces = [(0x2b22, x, z-1, 0), (0x2b39, x+direction, z, 3 if direction > 0 else 1)]
    if first:
        pieces.reverse()
    for index, piece in enumerate(pieces):
        shelf = 159-index
        if any(payload[10*index:10*index+10]) or struct.unpack_from('<I', dresser, 4*shelf)[0] != 0x7ffe:
            raise ValueError('Occupied fixture')
        struct.pack_into('<I6B', payload, index*10, *piece, 12, shelf, 112)
        struct.pack_into('<I', dresser, shelf*4, piece[0])
    inventory['Player 1 dresser'] = bytes(dresser)
    if payload != raw[12:-4] or inventory != actual:
        raise ValueError('Unexpected saved cells or reservations')
    _, current, layout, journal = snapshot(root/'1766'/lab, key, 17, 22)
    if layout != raw or journal != pending or current != actual:
        raise ValueError('Restart changed layout or storage')


def compare(root, cold, stream_run=1764):
    def folder(lab):
        return root/f'azdense{lab}/user/sdmc/Vapecord'

    for lab, (x, z, sign, first) in (COLD if cold else STREAM).items():
        bell_block = ((z-1)//16, x//16)
        cradle_block = (z//16, (x+sign)//16)
        if bell_block == cradle_block:
            raise ValueError('Both targets are in one block')
        # R1544 displays the cradle last. R1545 displays the bell last.
        # On restart the actor from the later block has priority.
        expected = int(bell_block > cradle_block) if cold else first
        if cold:
            if expected == first:
                raise ValueError('Cold control must reverse live order')
            check_save(root/'coldMotor1753', lab, x, z, sign, first)
        origin = (32*x+16, 32*z+16)
        offsets = (origin[0]-240, origin[1]-368)
        town = list(windows(folder(lab), 1766 if cold else stream_run, first, sign, True,
                            cold, corner=origin, setup_run=1765))
        for group in (expected, 1-expected):
            ref = ('UVYZ' if group else 'ABCD')[0 if sign == 1 else 2]
            room = windows(folder(ref), 1544+group, group, sign, False)
            peak, bad = differences(room, town, offsets)
            if group == expected:
                if bad or len(town) != 40:
                    raise ValueError(f'{lab} reach mismatch {bad}')
                print(lab, 'restart' if cold else 'stream', f'peak {peak:.6f}')
            elif not bad:
                raise ValueError('Control cannot distinguish target priority')


if __name__ == '__main__':
    for cold in (False, True):
        compare(Path(sys.argv[1]), cold)
