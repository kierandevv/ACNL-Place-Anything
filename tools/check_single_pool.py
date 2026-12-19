"""Check memory pressure and recovery with the same four loaded tables."""
from pathlib import Path
import sys

from check_table_waits import expected_files
from check_pickup_interruptions import check_actors, inventories, layout, layout_files, snapshots


def measure(root, run, n, lab):
    play, post, data = snapshots(root, lab, run)
    inv = inventories(data)
    if (inv != inventories((root/f'mount2178{lab}/post/garden_plus.dat').read_bytes())
            or layout_files(post) != expected_files(root/f'mount2186{lab}/post',
                                                    inv['Player 1 dresser'], True)):
        raise ValueError(f'Changed save R{run} {lab}')
    if any(r[4] or r[7] != 42 or r[5].bit_count() != r[6].bit_count() for r in play):
        raise ValueError('Input, generation or record count mismatch')
    for i in range(4):
        first = next(t for t, r in enumerate(play) if r[56+i])
        release = 420+n+(32 if n >= 4 and i >= 2 else 0)
        if not 1 <= first-release <= (6 if n < 4 else 9):
            raise ValueError(f'Unexpected table timing R{run} {lab}')
    check_actors(play[270:], n, 3, layout(n, 1), mask=3 if n%4 >= 2 else 1)
    removed = []
    for before, row in zip(play, play[1:]):
        lost = before[6] & ~row[6]
        tag = row[62]
        if bool(lost) != bool(tag >> 31):
            raise ValueError('Unexplained removal')
        if lost:
            victim = ((tag >> 16) & 255)-1
            if (lost != 1 << victim or tag & 255 != 53 or (tag >> 8) & 255 != 11
                    or row[61] >= 96000 or row[63] < 96*1024):
                raise ValueError('Unexpected pressure')
            removed.append(victim)
    before_fix = run == 2225 and lab in 'YZ'
    expected = {'Y': 30, 'Z': 29}[lab] if before_fix else 32
    if (len(removed) != (14 if before_fix else 0)
            or any(r[5].bit_count() != expected for r in play[520:])):
        raise ValueError(f'Unexpected settled count R{run} {lab}')
    last = next(r for r in play if (r[62] >> 8) & 255 == 11)
    if (last[61] < 96000) != before_fix:
        raise ValueError('Unexpected admission decision')
    reserve = min(r[63] for r in play[100:])
    if run == 2229 and reserve < 384*1024:
        raise ValueError('Structure reserve breached')
    print(run, lab, last[61], len(removed), expected, reserve)
    return last[61]


if __name__ == '__main__':
    for n, lab in enumerate('ABCDUVYZ'):
        old, new = (measure(Path(sys.argv[1]), run, n, lab) for run in (2225, 2229))
        if new-old != 4096:
            raise ValueError(f'Unexpected allocation change {lab}')
