"""Check forced villager crossings separately from native seat and idle motion."""
from pathlib import Path
import sys

import numpy as np

from compare_adjacent_seats import capture, coordinates
from compare_turn_pickup import read


def crossing(rows, run, pair, visit, idle):
    """Verify the controlled path, then leave the released actor to the game."""
    delay = 48 if run == 2046 else 0
    centre = 1296 + visit*(32 if pair % 2 else -32)
    direction = 1 if pair % 2 else -1
    if run == 2047:
        run = 2045 if pair % 2 else 2044
    release = {2044: idle, 2045: idle-15}.get(run, 305+delay)
    for t, row in enumerate(rows):
        if not 200+delay <= t <= 305+delay:
            if row[7]:
                raise ValueError('Unexpected villager outside the test window')
            continue
        if not row[7]:
            raise ValueError('Missing villager')
        if release <= t < 305+delay:
            continue
        x = centre + direction*max(-48, min(48, 2*(t-idle-delay)))
        z = 1104 if t == 305+delay else 1008
        if row[7] != (x << 16 | z):
            raise ValueError(f'Wrong villager position at {t}')
    return run


def compare(root):
    results = {run: [] for run in range(2043, 2047)}
    for pair, lab in enumerate('ACUY'):
        room = capture(root, lab, 2006)
        for run in range(2043, 2048):
            path = root/f'azdense{pair}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = read(path, 1600)
            actors = rows[520][8:10]
            if run == 2045 and pair == 1:
                if actors[0] or not actors[1] or any(r[8] or r[2] != 0x2a6a for r in rows[138:260]):
                    raise ValueError('Expected refused first placement')
                continue
            if (not all(actors) or actors[0] == actors[1] or
                    any(r[8:10] != actors for r in rows[520:1360]) or any(rows[-1][8:11])):
                raise ValueError('Seat creation or cleanup failed')
            for j in range(2):
                start = 520+420*j
                part = rows[start:start+420]
                ref = room[520+320*j:840+320*j]
                seat = 0x2a6a if (pair >= 2) != bool(j) else 0x29ef
                idle = 266 if seat == 0x2a6a else 249
                if rows[1381+100*j][2] != seat:
                    raise ValueError('Wrong seat returned')
                for t in range(90, 320):
                    a, b = part[t], ref[t]
                    if a[2:5] != b[2:5] or a[14:] != b[14:]:
                        raise ValueError(f'Input, pocket, clip, yaw or action changed at {t}')
                    if t < idle and a[6] != actors[1-j]:
                        raise ValueError('Lost seat ownership')
                    if t <= idle and a[10] != int(t >= idle-28):
                        raise ValueError('Wrong landing reservation')
                if any(r[15] != 6 or r[3] for r in part[idle:]):
                    raise ValueError('Expected uninterrupted idle')
                pos = coordinates(part)
                target = coordinates(ref)+[1056, 112, 608]
                if not np.max(np.abs(pos[90:idle+1]-target[90:idle+1])) <= .001:
                    raise ValueError('Drift during stand-up')
                if (run, pair) in ((2044, 0), (2047, 3)):
                    if any(r[7] for r in part):
                        raise ValueError('Expected no walker in excluded profile')
                    continue
                scenario = crossing(part, run, pair, j, idle)
                drift = np.abs(pos[idle:]-target[idle]).max(axis=1)
                if not np.isfinite(drift).all() or (scenario == 2045 and drift.max() > .001):
                    raise ValueError('Unexpected movement with clear landing')
                centre = 1296 + j*(32 if pair % 2 else -32)
                left = next((t for t in range(idle, 420)
                             if int(pos[t, 0]//32) != centre//32 or int(pos[t, 2]//32) != 31), 420)
                if any(part[t][10] != int(t <= left) for t in range(idle, 420)):
                    raise ValueError('Landing reservation lost early or retained after leaving')
                results[scenario].append(float(drift[-1]))
    for run, values in results.items():
        print(run, len(values), 'visits, final largest-axis displacement',
              round(min(values), 3), 'to', round(max(values), 3))


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
