"""Compare loaded table restoration at player and villager contact boundaries."""
from pathlib import Path
import struct
import sys

from check_pickup_interruptions import check_actors, inventories, layout, layout_files, snapshots


def position(row):
    return struct.unpack('<ff', struct.pack('<II', *row[61:63]))


def check(root, run, n, lab):
    prior = root/f'mount2178{lab}/post'
    play, post, data = snapshots(root, lab, run)
    if (inventories(data) != inventories((prior/'garden_plus.dat').read_bytes())
            or layout_files(post) != layout_files(root/f'mount2186{lab}/post')):
        raise ValueError('Inventory or layout mismatch')
    if any(r[4] or r[7] != 42 for r in play[:700]):
        raise ValueError('Unexpected input or layout generation')
    events = [(t, row[63] & 15) for t, row in enumerate(play[:700]) if row[63] & 15]
    first = [next(t for t, row in enumerate(play) if row[word]) for word in (56, 8, 14)]
    if run == 2191:
        if first != [3, 7, 8] or events != [(3, 4)] or position(play[3]) != (1296, 879):
            raise ValueError('Exact contact blocked')
    elif run == 2192:
        if (first != [281, 282, 283] or events != [(3, 9), (281, 4)]
                or any(position(r) != (1296, 878.75) for r in play[:280])
                or position(play[280]) != (1296, 879)):
            raise ValueError('Incorrect wait for player')
    else:
        release = 280+n
        if (any(not r[63] & 16 for r in play[:release+1])
                or any(position(r) != (1296, 879) for r in play[:release+1])
                or not events or events[-1][1] != 4 or events[-1][0] != first[0]
                or any(code != 10 for t, code in events[:-1])
                or first != [first[0], first[0]+1, first[0]+2]):
            raise ValueError('Unexpected NPC refusal or restore order')
        delay = first[0]-release
        waits = len(events)-1
        probes = [t for t, row in enumerate(play[:700]) if row[63] & 32]
        if run == 2195:
            if not 1 <= delay <= 15 or waits not in (18, 19) or probes:
                raise ValueError('Unexpected original poll timing')
        elif (not 1 <= delay <= 3 or waits != 1 or not probes
              or any(b-a != 3 for a, b in zip(probes, probes[1:]))):
            raise ValueError(f'Late release or extra attempts {lab} {delay} {waits}')
        print(f'R{run} {lab} delay {delay}, blocked attempts {waits}, checks {len(probes)}')
    start = max(250, first[-1]+1)
    check_actors(play[start-250:], n, 3, layout(n, 1), mask=3 if n%4 >= 2 else 1)


if __name__ == '__main__':
    for run in (2191, 2192, 2195, 2198):
        for n, lab in enumerate('ABCDUVYZ'):
            check(Path(sys.argv[1]), run, n, lab)
        print(f'R{run} all eight copies passed')
