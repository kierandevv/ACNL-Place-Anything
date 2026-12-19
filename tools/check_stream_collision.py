"""Compare both cushion locations with streaming frozen around a single transfer."""
from pathlib import Path
import sys

from check_cluster_walk import (KEY, PREFIX, ROW, check_buildings, check_town,
                                decode, inventories, layout_files, pos, resident_key)


def inspect(root, run, n, lab):
    source = root/f'open2269{lab}'
    post = root/f'mount{run}{lab}/post'
    data = (post/'garden_plus.dat').read_bytes()
    check_town(data)
    check_buildings(data)
    expected = layout_files(source)
    actual = layout_files(post)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        if actual[name] != expected[name]:
            raise ValueError('Layout changed during unsaved probe')
    if resident_key(data, 1) != KEY or inventories(data) != inventories(
            (source/'garden_plus.dat').read_bytes()):
        raise ValueError('Inventory or resident changed')
    pieces = decode(expected[f'{PREFIX}-0.bin'], KEY, 0)[1]
    trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(trace.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != 2200 or any(r[:2] != (n, i) for i, r in enumerate(rows))
            or any(r[2:4] != (0, i) or r[60] >> 28 for i, r in enumerate(play))):
        raise ValueError('Invalid trace')
    start, old, new = play[-1][48:51]
    if (not 0 < start < len(play)-170 or old == new
            or any(pieces[i][0] != 0x2d42 for i in (old, new))):
        raise ValueError('Missing cushion pair')
    before = play[start-1][16:48]
    slot = before.index(old+1)
    if new+1 in before or not all(before):
        raise ValueError('Unexpected initial actors')
    moved = run == 2328
    removed = run == 2332
    after = list(before)
    if moved:
        after[slot] = new+1
    if removed:
        after[slot] = 0
    samples = play[start:start+170]
    if (any(r[16:48] != tuple(after) or r[48:51] != (start, old, new)
            or r[53] != 42 for r in samples)
            or sum(bool(r[62] & (1 << 29)) for r in play) != int(moved)):
        raise ValueError('Unexpected actor transfer')
    travel = []
    motions = []
    for index, t in ((old, 60), (new, 130)):
        x, z = pieces[index][1:3]
        origin = (x*32+16, z*32+48)
        if pos(samples[t]) != origin:
            raise ValueError('Unexpected approach')
        distance = origin[1] - pos(samples[t+30])[1]
        occupied = not removed and (index == new) == moved
        if (occupied and distance != 1) or (not occupied and distance <= 1):
            raise ValueError(f'Unexpected travel R{run} {lab} {index} {distance}')
        motions.append([(pos(r), r[51:53]) for r in samples[t:t+31]])
        travel.append(round(distance, 3))
    return (old, new), travel, motions


if __name__ == '__main__':
    for n, lab in enumerate('ABCDUVYZ'):
        control, before, original = inspect(Path(sys.argv[1]), 2327, n, lab)
        transferred, after, moved = inspect(Path(sys.argv[1]), 2328, n, lab)
        retired, empty, reference = inspect(Path(sys.argv[1]), 2332, n, lab)
        if not control == transferred == retired:
            raise ValueError(f'Different locations {lab}')
        if moved[0] != reference[0] or original[1] != reference[1]:
            raise ValueError(f'Motion differs from empty site {lab}')
        print(lab, control, before, after, empty)
