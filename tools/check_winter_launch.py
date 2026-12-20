"""Check winter launches in the mixed EUR WA town without moving NPCs or snowballs."""
import argparse
from itertools import groupby
from pathlib import Path

from check_mixed_registry import ROW, mask, point, verify_recovery
from check_mixed_tables import tables


def read_launch(root, run, label):
    bits = 'ABCDUVYZ'.index(label) % 4
    data, files = tables(root, bits)
    verify_recovery(root, run, label, root/('tables2926'+'UVYZ'[bits]), data, files)
    log = (root/f'wall{run}{label}.log').read_bytes().lower()
    if b'unmapped' in log or b'exception type:' in log:
        raise ValueError(f'R{run} {label} game error')
    path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
    trace = list(ROW.iter_unpack(path.read_bytes()))
    rooms = [room for room, _ in groupby(trace, key=lambda r: r[2])]
    if (rooms != [94, 99, 0] or len(trace) != (2400 if run < 3800 else 2600)
            or any(r[:2] != (bits+4, t) for t, r in enumerate(trace))):
        raise ValueError(f'{path} incomplete launch')
    start = next(r[1] for r in trace if r[3] != 0xffffffff)
    if not 1500 <= start < 1660 or any(r[3] != t for t, r in enumerate(trace[start:])):
        raise ValueError(f'{path} missed entry')
    return trace, start


def check_shapes(trace, start):
    # This list is queried before the one containing the furniture.
    base = trace[1500][13]
    if not base or any(r[45] != 7 for r in trace[1500:start]):
        raise ValueError('Unexpected collision state before the first route update')
    for r in trace[1500:]:
        if r[46] != 4:
            raise ValueError(f'Unexpected list length at input {r[1]}')
        for i in range(4):
            entry = base + 44*i
            if (r[13+i] != entry or r[32+i] != entry+16
                    or r[36+i] != 0x200 or r[40+i] != 2):
                raise ValueError(f'Collision entry {i} changed at input {r[1]}')


def check(root, run, label):
    trace, start = read_launch(root, run, label)
    play = trace[start:]
    at_door = run < 3796
    walking = run >= 3804
    if run >= 3800:
        check_shapes(trace, start)
    north = bool(play[0][0] % 2)
    origin = (2096, 112, 2144) if at_door else (1328, 112, 1376 if north else 720)
    if point(play[0], 5) != origin or play[0][4] != int(not at_door):
        raise ValueError(f'R{run} {label} wrong starting point')
    if walking:
        opened = next(r[3] for r in play if r[28])
        if opened != (84 if north else 88):
            raise ValueError(f'R{run} {label} unexpected opening time')
        for leg in range(2):
            south = north == bool(leg)
            end = play[420*leg+390]
            z = point(end, 5)[2]
            if (play[420*leg+70][4] != (0x80000000 if south else 0x40000000)
                    or (z < 1366 if south else z > 730) or end[12].bit_count() != 32
                    or end[28] != (204 if run % 4 else 208)*1024):
                raise ValueError(f'R{run} {label} interrupted walk {leg}')
    first = next((r[3] for r in play if r[44]), None)
    if first != (None if at_door else 3):
        raise ValueError(f'R{run} {label} unexpected pool expansion')
    previous = 0
    for t, r in enumerate(play):
        live = mask(r, 10)
        drawn = mask(r, 19)
        if live != mask(r, 17) or live.bit_count() != r[12].bit_count() or drawn & ~live or r[29]:
            raise ValueError(f'R{run} {label} actor mismatch at {t}')
        if r[45] != 7 + drawn.bit_count() + (previous & ~live).bit_count():
            raise ValueError(f'R{run} {label} collision count at {t}')
        previous = live
        if r[46] != 4 or r[61] or r[62]:
            raise ValueError(f'R{run} {label} unexpected list length or obstruction at {t}')
        if not walking:
            if r[4] != int(not t and not at_door) or point(r, 5) != point(play[0], 5):
                raise ValueError(f'R{run} {label} player moved at {t}')
            if t >= 140 and drawn.bit_count() != (0 if at_door else 24):
                raise ValueError(f'R{run} {label} unexpected stationary coverage')
    print(run, label, start, len(play), max(r[45] for r in play))


def main(root):
    for run in range(3792, 3808, 2):
        for label in ('UVYZ' if run % 4 else 'ABCD'):
            check(root, run, label)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    main(parser.parse_args().root)
