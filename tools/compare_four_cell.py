"""Check paired four-cell tabletop placements, attachment and Y pickups in Azahar."""
import csv
from pathlib import Path
import struct
import sys

from compare_eject import read

ROCK = 0x2e71
SPAN = 940


def phase(t, start, pickup):
    if t < start or t >= pickup+7:
        return 999
    if t >= pickup:
        return 6
    return 0 if t < start+46 else 1 if t == start+46 else 2


def turn_sample(t, direction=1):
    """Stick sequence, clip, phase and yaw for one right and one left turn."""
    returning = t >= 620
    left = returning != (direction < 0)
    elapsed = t - (620 if returning else 540)
    held = int(0 <= elapsed < 52)
    if 25 <= elapsed < 34:
        held |= 0x20000000 if left else 0x10000000
    clip = 159 if 2 <= elapsed < 54 else 12
    if 27 <= elapsed < 51:
        clip = 165 if left else 164
    turning = 26 <= elapsed < 41
    arc = 16384 if elapsed >= 41 else 1365*max(0, elapsed-28)
    yaw = direction*(16384-arc if returning else arc)
    return held, clip, turning, yaw & 0xffff


def verify_turn(rows, angles, item, centre, height, *, independent, modifier, end=0):
    """Compare the moving actor with the indoor base and verify attachment."""
    x, y, z = centre
    # A two-cell item turns toward the contacted end. Its trace records
    # the moving model centre instead of the rock's fixed local offset.
    direction = end or 1
    parent = angles[520][15]
    if parent >= 48:
        raise ValueError('Missing parent')
    for t in range(520, 710):
        row, arc = rows[t], angles[t]
        held, clip, turning, yaw = turn_sample(t, direction)
        if modifier and held:
            held |= 512
        if (row[3:5] != (held, clip) or arc[9:11] != (held, clip) or
                arc[:2] != row[:2] or arc[14] != row[15] or row[15] != 32768):
            raise ValueError(f'{item:04X} player input or pose at {t}')
        if row[5:7] != (2+int(turning and not independent), 2+int(turning and independent)):
            raise ValueError(f'{item:04X} wrong actor turning at {t}')
        # When the support turns, child world yaw commits on completion.
        if independent:
            expected = (0, yaw, yaw)
        else:
            previous = (direction*16384) & 0xffff if t >= 620 else 0
            child = previous if turning else yaw
            expected = (yaw, child, 0)
        if arc[2:5] != expected or arc[15] != parent:
            raise ValueError(f'{item:04X} yaw or parent at {t}')
        if (xyz(arc, 5) != (x+16*(end or -1), y, z+47) or
                (not end and xyz(arc, 11) != (0, height, 0))):
            raise ValueError(f'{item:04X} player or attachment moved at {t}')


def xyz(row, k):
    return struct.unpack('<3f', struct.pack('<3I', *row[k:k+3]))


def verify(rows, base, centre, height, *, early=False, angles=None, independent=False, modifier=False, top=ROCK, end=0):
    if len(rows) != SPAN:
        raise ValueError('Incomplete tabletop trial')
    if angles is not None:
        if len(angles) != SPAN:
            raise ValueError('Incomplete rotation trace')
        verify_turn(rows, angles, base, centre, height, independent=independent, modifier=modifier, end=end)
    floor, upper = rows[600][7:9]
    if not floor or not upper or floor == upper:
        raise ValueError(f'{base:04X} missing actor')
    x, y, z = centre
    buttons = {start+j: key for start, key in ((15, 1024), (120, 1), (210, 2),
               (275, 1024), (380, 1), (470, 2), (710, 2048), (840, 2048)) for j in range(4)}
    for t, row in enumerate(rows):
        pocket = (base if t < 138 or t >= 841 else top if
                  260 <= t < 398 or 714 <= t < 800 else 0x7ffe)
        grip = angles is not None and 520 <= t < 710
        if row[0] != (top if end else base) or row[2] != pocket or (not grip and row[3] != buttons.get(t, 0)):
            raise ValueError(f'{base:04X} item, transfer or input at {t}')
        if t >= 520 and not grip and row[4] != (166 if 712 <= t < 742 else 37 if 842 <= t < 868 else 12):
            raise ValueError(f'{base:04X} pickup clip at {t}')
        for j, (ptr, start, pickup) in enumerate(((floor, 138, 841), (upper, 398, 714))):
            state = phase(t, start, pickup)
            if early and state == 6:  # R2048 town recorded only active slots.
                state = 999
            if (not grip and row[5+j] != state) or row[7+j] != (ptr if state != 999 else 0):
                raise ValueError(f'{base:04X} actor {j} lifetime at {t}')
            if state != 999:
                k = 9+3*j
                dx, dz = 0, 0
                if j and end:
                    # The world actor changes cells only after the visual turn.
                    dx, dz = (16*end, 0) if 581 <= t < 661 else (0, 16)
                if xyz(row, k) != (x+dx, y+j*height, z+dz):
                    raise ValueError(f'{base:04X} actor {j} position {xyz} at {t}')


def turn_capture(root, lab, run, trial):
    folder = root/f'azdense{lab}/user/sdmc/Vapecord'
    count = 9 if run in (2051, 2052) else 1
    return tuple(read(folder/f'{name}{run}.bin', count*SPAN)[trial*SPAN:(trial+1)*SPAN]
                 for name in ('Pa', 'Arc'))


def refused_support(rows, item):
    if (any(r[0] != item or r[7] or r[5] != 999 for r in rows) or
            any(r[2] != item for r in rows[:260]) or
            any(r[2] != ROCK for r in rows[711:800]) or
            any(r[4] != 37 for r in rows[712:738]) or
            any(r[6] != phase(t, 398, 711) for t, r in enumerate(rows))):
        raise ValueError('Unexpected floor control after refused support')


def turns(root, bases):
    passed = set()
    for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
        for trial in range(9):
            item = bases[(4*trial+col) % len(bases)]
            room, ref = turn_capture(root, inside, 2051, trial)
            height = xyz(room[600], 12)[1]
            if not 16 <= height <= 30:
                raise ValueError('Unexpected support height')
            verify(room, item, (256, 0, 352), height, angles=ref, modifier=True)
            for run in (2051, 2052):
                rows, arc = turn_capture(root, outside, run, trial)
                if run == 2051 and (outside, trial) in (('D', 5), ('Z', 8)):
                    refused_support(rows, item)
                    rows, arc = turn_capture(root, outside, 2053, 0)
                independent = run == 2051
                centre = (1280 if outside == 'D' else 1312, 112, 960)
                verify(rows, item, centre, height, angles=arc, independent=independent, modifier=independent)
                for t in range(520, SPAN):
                    if (room[t][4] != rows[t][4] or room[t][15] != rows[t][15] or
                            ref[t][2] != arc[t][3 if independent else 2]):
                        raise ValueError(f'{item:04X} turn or pickup mismatch at {t}')
                passed.add((item, independent))
    if len(passed) != 2*len(bases):
        raise ValueError('Missing rotation coverage')
    print(len(bases), 'supports turned both ways independently and together')


def compare(root):
    with (root/'catalog.csv').open(newline='') as src:
        bases = [int(r['item_hex'], 16) for r in csv.DictReader(src)
                 if r['shape'] == '2' and r['tabletop'] == 'support candidate']
    if len(bases) != 35 or len(set(bases)) != 35:
        raise ValueError('Unexpected four-cell support catalog')
    heights = set()
    for col, (inside, outside) in enumerate(('AB', 'CD', 'UV', 'YZ')):
        room, first, town = [read(root/f'azdense{n}/user/sdmc/Vapecord/Pa{run}.bin', 9*SPAN)
                             for n, run in ((inside, 2048), (outside, 2048), (outside, 2049))]
        x = 1280 if outside == 'D' else 1312
        for trial in range(9):
            start = trial*SPAN
            item = bases[(4*trial+col) % 35]
            a, b, c = (log[start:start+SPAN] for log in (room, first, town))
            height, = struct.unpack('<f', struct.pack('<I', a[600][13]))
            if not 16 <= height <= 30:
                raise ValueError('Unexpected indoor height')
            heights.add(height)
            verify(a, item, (256, 0, 352), height)
            verify(b, item, (x, 112, 960), height, early=True)
            if item == 0x2e84:
                # The driver continued with the rock after Display refused the base.
                refused_support(c, item)
                for lab in 'BDVZ':
                    retry = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa2050.bin', SPAN)
                    verify(retry, item, (1280 if lab == 'D' else 1312, 112, 960), height)
                    if any(r[15] != ref[15] for r, ref in zip(retry, a)):
                        raise ValueError(f'2E84 yaw mismatch in {lab}')
                c = None
            else:
                verify(c, item, (x, 112, 960), height)
            for t, (ref, original) in enumerate(zip(a, b)):
                mirrored = (-ref[15]) % 65536 if outside == 'D' else ref[15]
                if original[15] != mirrored or (c is not None and c[t][15] != ref[15]):
                    raise ValueError(f'{item:04X} yaw mismatch at {t}')
    print('35 supports plus a repeat, heights', sorted(heights))
    turns(root, bases)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
