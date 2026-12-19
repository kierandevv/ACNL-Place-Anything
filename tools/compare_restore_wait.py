"""Compare R1987 and R1988 temporary panel obstruction and free approaches."""
import argparse
from pathlib import Path

from compare_extra_pool import METHOD, check_building_run
from compare_mount_recovery import snapshot
from compare_turn_pickup import read


def verify(rows, blocked):
    starts = []
    for cycle in range(8):
        part = rows[cycle*500:(cycle+1)*500]
        expected = (cycle+1)*10 if blocked else 0
        if part[179][7] != expected or part[-1][7] != expected:
            raise ValueError(f'Unexpected villager wait count in cycle {cycle}')
        if blocked and part[179][11] != (40 << 16 | 25):
            raise ValueError('Unexpected blocked cell')
        for t, r in enumerate(part):
            if r[0] != METHOD or r[2:4] != (32, 32) or any(r[8:11]) or r[15]:
                raise ValueError(f'Unexpected restore decision at {r[1]}')
            if r[12:14] != ((1328, 976) if t < 380 else (2096, 2144)):
                raise ValueError(f'Unexpected route at {r[1]}')
            if blocked and t < 180 and r[14].bit_count() > 30:
                raise ValueError('Early admission')
            if blocked and 90 <= t < 180:
                if r[4:7] != (30, 15, 15) or r[14] != 0x3fffffff:
                    raise ValueError('Missing neighbours while blocked')
            if (213 if blocked else 63) <= t < 380:
                if r[4:7] != (32, 16, 16) or r[14] != 0xffffffff:
                    raise ValueError(f'Incomplete restore at {r[1]}')
            if t >= 480 and (any(r[4:7]) or r[14]):
                raise ValueError('Incomplete unload')
        starts.append(next(t for t, r in enumerate(part) if r[4] == 32))
    return starts


def compare(root, run):
    for i in '0123':
        blocked = (run == 1987) == (i in '01')
        path = root/f'azdense{i}/user/sdmc/Vapecord/Pa{run}.bin'
        starts = verify(read(path, 4000), blocked)
        initial = root/f'mount1983{i}/post'
        post = root/f'mount{run}{i}/post'
        check_building_run(root, i, run, initial, post, 1)
        if snapshot(initial) != snapshot(post):
            raise ValueError('Changed inventory or placement')
        print(run, i, 'blocked' if blocked else 'free', starts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    for trial in (1987, 1988):
        compare(args.root, trial)
