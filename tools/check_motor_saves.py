"""Check motor Display, two toggles, pickup and five separate EUR WA boots."""
from pathlib import Path
import struct
import sys

from check_layout import fingerprint
from compare_turn_pickup import read
from service_saves import snapshot

EMPTY = 0x7ffe
MOTORS = {'U': 0x2c2a, 'V': 0x2c3f, 'Y': 0x309c, 'Z': 0x2b3c}
TOPS = {'U': 0x2c2a, 'V': 0x309c, 'Y': 0x2c2a, 'Z': 0x2b3c}
TABLE = 0x29e5


def check_trace(rows, phase, item, powers, turn=0, side=False):
    if not rows or any(r[0] != item for r in rows):
        raise ValueError('Unexpected item')
    if phase < 4 and (rows[1400][14:] != (1400, 8) or
                      (not turn and (rows[1400][3] != 6 or rows[1402][3] != 15))):
        raise ValueError('Missing save request')
    if phase == 4:
        if any(r[0] != item or r[2] != item or r[5:] !=
               (99, 999, 999, 0, 0, 0, 0, 999, 999, 0, 0) for r in rows):
            raise ValueError('Item missing or still reserved after final restart')
        if turn and any(r[3] != 1 for r in rows[240:]):
            raise ValueError('Lost or rotated support after pickup')
        return
    if phase == 0:
        if not turn and (rows[440][15] != 1 or not rows[458][9] or
                         any(r[2] != (item if t >= 320 else EMPTY) for t, r in enumerate(rows[:458]))):
            raise ValueError('Failed to Display from pocket 12')
        if turn:
            if (rows[320][2] != TABLE or rows[440][15] != 1 or rows[458][3] != 1
                    or rows[580][2] != item or rows[700][15] != 1 or not rows[718][9]
                    or rows[897][15] != (513 | (0x10000000 if turn == 1 else 0x20000000))):
                raise ValueError('Missing support, child or independent turn')
    start = (718 if turn else 458) if not phase else 0
    end = 801 if phase == 3 else 1400
    first = next((t for t in range(start, start+240) if rows[t][9]), None)
    if first is None:
        raise ValueError('Missing motor on return')
    ready = next((t for t in range(first, first+90) if rows[t][12] == 2), None)
    if ready is None:
        raise ValueError('Motor never reached idle')
    initial = powers[phase-2] if phase >= 2 else 0
    for t in range(start, end):
        r = rows[t]
        toggle = phase in (1, 2) and t >= 806 and not (side and item == 0x2c2a)
        power = powers[phase-1] if toggle else initial
        on = power-1 if power else int(item == 0x2b3c)
        state = 2 if toggle and not on and t < 816 else on
        rotation = turn if phase or t >= 898 else 0
        if (r[2] != EMPTY or r[5] != power or r[8] != (0x0c001e28 | rotation << 16)
                or r[10:12] != (159 if turn else 160, item)):
            raise ValueError(f'Layout or inventory at {t}')
        if turn and t >= (ready+2 if phase else 950) and r[3] != (3 | turn << 18):
            raise ValueError(f'Attachment or heading at {t}')
        if t >= first and (r[9] != rows[first][9] or r[6:8] != (on, on)):
            raise ValueError(f'Actor or switch bits at {t}')
        motion = 3 if turn and not phase and 898 <= t < 913 else 2
        if t >= ready and (r[12] != motion or r[13] != state):
            raise ValueError(f'Motor phase at {t}')
    if phase in (1, 2) and any(rows[t][15] != int(800 <= t < 805) for t in range(780, 820)):
        raise ValueError('Wrong switch input')
    if side and any(r[4] != 159 for r in rows[802:808]):
        raise ValueError('Side tap did not reach the motor')
    returned = 804 if turn else 801
    if phase == 3 and (rows[800][15] != 2048 or rows[802][4] != (166 if turn else 37) or
                       any(r[2] != item or any(r[8:12]) for r in rows[returned:1401])):
        raise ValueError('Pickup left a reservation or failed to return item')


def side_control(root, name, item, powers, turn, key):
    """R1759 branched from R1758. Only the two unrestricted controls changed."""
    trace = root/f'azdense{name}/user/sdmc/Vapecord/Pa1759.bin'
    check_trace(read(trace, 1640), 1, item, powers, turn, side=True)
    saves = root/'coldMotor1753'
    old, initial, original, journal = snapshot(saves/'1758'/name, key, 17, 22)
    changed = item != 0x2c2a
    garden, inv, raw, pending = snapshot(saves/'1759'/name, key, 17+changed, 22)
    if old == garden or inv != initial:
        raise ValueError('Missing side-control save or inventory changed')
    if not changed:
        if pending != journal or raw != original:
            raise ValueError('Side tap changed front-only mixer')
    else:
        payload = bytearray(original[12:-4])
        payload[16] = turn | (powers[0] << 2)
        if raw[12:-4] != payload or pending[1816:1824] != garden[160:164]+garden[0x6c28:0x6c2c]:
            raise ValueError('Wrong saved state after side tap')


def verify(root, name, item, turn=0):
    saves = root/'coldMotor1753'
    start = saves/'start'
    key = fingerprint((start/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
    previous, baseline, original, journal = snapshot(start, key, 16, 20)
    if any(original[12:32 if turn else 22]):
        raise ValueError('Occupied fixture slot')
    powers = (1, 2) if item == 0x2b3c else (2, 1)
    if turn:
        side_control(root, name, item, powers, turn, key)
    prior = original
    runs = (1758, 1760, 1761, 1762, 1763) if turn else range(1753, 1758)
    for phase, run in enumerate(runs):
        folder = saves/str(run)/name
        trace = root/f'azdense{name}/user/sdmc/Vapecord/Pa{run}.bin'
        check_trace(read(trace, 2000 if phase == 4 else 1640), phase, item, powers, turn)
        outside = phase < 3
        gen = min(17+phase, 20)
        garden, inv, raw, pending = snapshot(folder, key, gen, 20+outside+bool(turn))
        if phase < 4:
            if (garden == previous or pending[1816:1824] != garden[160:164]+garden[0x6c28:0x6c2c]):
                raise ValueError(f'Native save and journal disagree at {run}')
            fallback = prior
        elif pending != journal or raw != prior:
            raise ValueError('Passive boot changed the layout')
        if (folder/f'Outdoor-{key:08X}-{1-gen%2}.bin').read_bytes() != fallback:
            raise ValueError('Previous generation changed')
        payload = bytearray(original[12:-4])
        expected = baseline.copy()
        if turn:
            struct.pack_into('<I6B', payload, 0, TABLE, 40, 30, 0, 12, 159, 112)
            dresser = bytearray(expected['Player 1 dresser'])
            if struct.unpack_from('<I', dresser, 159*4)[0] != EMPTY:
                raise ValueError('Occupied support shelf')
            struct.pack_into('<I', dresser, 159*4, TABLE)
            expected['Player 1 dresser'] = bytes(dresser)
        shelf = 158 if turn else 159
        if outside:
            power = 0 if phase == 0 else powers[phase-1]
            struct.pack_into('<I6B', payload, 10 if turn else 0, item, 168 if turn else 40,
                             30, power*4+turn, 12, shelf, 1 if turn else 112)
        field, index = ('Player 1 dresser', shelf) if outside else ('Player 1 pockets', 12)
        slots = bytearray(expected[field])
        if struct.unpack_from('<I', slots, 4*index)[0] != EMPTY:
            raise ValueError('Occupied inventory slot')
        struct.pack_into('<I', slots, 4*index, item)
        expected[field] = bytes(slots)
        if raw[12:-4] != payload or inv != expected:
            raise ValueError(f'Unexpected inventory or layout after {run}')
        prior, previous, journal = raw, garden, pending


if __name__ == '__main__':
    for lab, motor in MOTORS.items():
        verify(Path(sys.argv[1]), lab, motor)
        print(f'{motor:04X} four saves and final pickup reload passed')
    for lab, motor in TOPS.items():
        verify(Path(sys.argv[1]), lab, motor, 1 if lab in 'UV' else 3)
        print(f'{motor:04X} tabletop {lab} passed')
