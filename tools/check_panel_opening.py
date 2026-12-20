"""Check private Hardware32 panel restore decisions against the source save."""
import argparse
from pathlib import Path
import struct

from compare_extra_pool import METHOD, RESERVE, check_building_run
from compare_mount_recovery import snapshot

ROW = struct.Struct('<48I')
FULL = (1 << 32)-1
RESTORED = 17
VISITOR = 20


def check_cycle(rows, pieces, links):
    records = list(pieces)
    restored = set()
    waits = []
    ready = None
    if len(rows) != 600:
        raise ValueError('Incomplete approach')
    for t, row in enumerate(rows):
        if row[4:6] != ((1328, 976) if t < 400 else (2096, 2144)):
            raise ValueError(f'Wrong player position at {row[0]}')
        if row[1:3] != (METHOD, 32) or row[10] != 32:
            raise ValueError('Unexpected model pool, actor limit or record count')
        if row[14].bit_count() != row[11] or row[11] > row[3].bit_count():
            raise ValueError(f'Inconsistent ready mask at {row[0]}')
        for i, entry in enumerate(row[16:]):
            if not entry:
                continue
            reason, x, z, support = entry.to_bytes(4, 'little')
            shelf = records[i]
            if pieces[shelf][1:3] != (x, z):
                raise ValueError(f'Wrong coordinates for record {i}')
            if support != (1+records.index(links[shelf]) if shelf in links else 0):
                raise ValueError(f'Wrong attachment for record {i}')
            if reason == VISITOR:
                px, pz = (row[15] >> 16)/8, (row[15] & 65535)/8
                if support or not (32*x-15.5 <= px < 32*x+47.5 and 32*z-15.5 <= pz < 32*z+47.5):
                    raise ValueError(f'Unverified visitor at {row[0]}')
                waits.append((t, i))
                continue
            if reason != RESTORED or i in restored or (support and support-1 not in restored):
                raise ValueError(f'Unexpected decision {reason} on {i} at {row[0]}')
            restored.add(i)
        if t < 400 and row[11] == 32 and ready is None:
            ready = t
        if t >= 540 and (row[3] or any(row[11:15])):
            raise ValueError('Incomplete distance unload')
        if t < 400 and ready is not None:
            if row[11:15] != (32, 16, 16, FULL) or row[7] < RESERVE:
                raise ValueError(f'Missing lit attachment or insufficient reserve at {row[0]}')
    if len(restored) != 32 or ready is None or (not waits and ready > 63):
        raise ValueError(f'Incomplete approach at {rows[0][0]}, restored {len(restored)}, {waits=}')
    return ready, len(waits)


def verify(root, run, lab):
    seed = root/f'mount1983{lab}/post'
    post = root/f'mount{run}{lab}/post'
    check_building_run(root, lab, run, seed, post, advances=1)
    before = snapshot(seed)
    if before != snapshot(post):
        raise ValueError('Inventory, generation, layout or supports changed')
    pieces, links = before[2:]
    if len(pieces) != 32 or len(links) != 16 or len(set(links.values())) != 16:
        raise ValueError('Expected sixteen mounted pairs')
    if len({pieces[k][0] for k in links}) != (1 if lab in '01' else 16):
        raise ValueError('Unexpected lamp variety')
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != 3600:
        raise ValueError(f'Incomplete R{run} {lab}')
    decisions = 0
    for t, row in enumerate(rows):
        decisions += sum(bool(x) for x in row[16:])
        if (row[0], row[9]) != (t, decisions):
            raise ValueError(f'Missing update or decision at {t}')
    return [check_cycle(rows[t:t+600], pieces, links) for t in range(0, 3600, 600)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('runs', type=int, nargs='+')
    args = parser.parse_args()
    for run in args.runs:
        for lab in '0123':
            result = verify(args.root, run, lab)
            print(f'R{run} {lab} (ready, visitor waits) {result}')
