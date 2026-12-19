"""Check the isolated R1691–93 doorway trials against recorded inputs."""
import argparse
from pathlib import Path

from compare_drag import value
from compare_turn_pickup import read


def captures(root, run, ids, count):
    for lab, building in zip('ABCDUVYZ', ids, strict=True):
        path = root / f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = read(path, count)
        if any(r[0] != building for r in rows):
            raise ValueError(f'Wrong building in {path}')
        yield lab, rows


def compare(root):
    blocked = placed = 0
    public = (0x50, 0x54, 0x58)
    for run, homes in [(1691, (0, 8, 9, 10, 11)), (1692, (12, 13, 14, 15, 16))]:
        for lab, rows in captures(root, run, homes + public, 1200):
            for offset in (0, 400, 800):
                trial = rows[offset:offset+400]
                r = trial[140]
                if r[3] != 1 or r[14:] != (32768, 22) or r[9] != (offset < 800):
                    raise ValueError(f'Unexpected approach {run}{lab} at {offset}')
                aligned = (value(r[11])//32, value(r[13])//32) == (r[5], r[6]+1)
                if not aligned and (run, lab, offset) != (1691, 'D', 0):
                    raise ValueError('Player moved off target')
                if offset < 800:
                    if r[8] or any(x[7] or x[4] != 0x2A6A for x in trial):
                        raise ValueError('Doorway placement or pocket change')
                    blocked += int(aligned)
                elif trial[180][7]:
                    if trial[180][4] != 0x7FFE or trial[320][3] != 2048:
                        raise ValueError('Missing pocket removal or pickup input')
                    placed += 1
                if trial[-1][7] or trial[-1][4] != 0x2A6A:
                    raise ValueError('Stool missing after trial')
    rooms = {0: 3, 0x50: 38, 0x54: 2, 0x58: 43}
    for lab, rows in captures(root, 1693, (0, 9, 12, 13, 16) + public, 840):
        if any(r[8] & 4 or not r[9] & 4 for r in rows[26:28]):
            raise ValueError(f'Unprotected approach in {lab}')
        last = rows[-1]
        if last[0] in rooms:
            if (rooms[last[0]] not in {r[2] for r in rows} or last[2] or
                    abs(value(last[11])-32*last[5]-16) > 0.1 or
                    abs(value(last[13])-32*last[6]-64) > 0.1):
                raise ValueError(f'Room round trip failed in {lab}')
    if (blocked, placed) != (31, 13):
        raise ValueError(f'Unexpected counts {blocked}, {placed}')
    print(f'{blocked} aligned refusals, {placed} placements with pickup, 4 room returns')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
