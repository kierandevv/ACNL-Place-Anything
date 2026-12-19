"""Check R1706–09 EUR WA street lamp and table recovery captures."""
import argparse
from pathlib import Path

from compare_ground_changes import MASKS, expect
from compare_turn_pickup import read


def project(rows, state, x, z):
    site = (z << 24 | x << 16 | 0xbe) if state else 0xfc
    if any((r[2] >> 16) & 255 != state or r[5] != site for r in rows):
        raise ValueError('Unexpected in-game project or state')
    for r in rows[500::100]:
        if bool(r[7] & 0x1000) != bool(state) or bool(r[12] & 0x1000) == bool(state):
            raise ValueError('Wrong collision or placement permission at project')
        if r[13:15] != (0x7ffe, 0xffffffff):
            raise ValueError('Ground item or lock at test site')


def compare(root):
    for index, lab in enumerate('ABCDUVYZ'):
        folder = root / f'azdense{lab}/user/sdmc/Vapecord'
        single = lab in 'ABUV'
        state = 4 if index % 2 else 1
        x, z = (43, 29) if single else (41, 30)
        if lab in 'UVYZ':
            project(read(folder/'Pa1706.bin', 1200), 0, x, z)
        first = read(folder/'Pa1707.bin', 600)
        project(first, 0 if single else state, 41, 30)
        blocked = read(folder/'Pa1708.bin', 1200)
        project(blocked, state, x, z)
        cleared = read(folder/'Pa1709.bin', 1200)
        project(cleared, 0, x, z)
        full = MASKS[index-4] if index >= 4 else 0xffffffff
        affected = 0x40 if single else 0x10c if lab in 'YZ' else 0
        expect(blocked, 500, 1200, full & ~affected)
        expect(cleared, 500, 1200, full)
        if lab in 'YZ':
            for trial in (first, blocked):
                expect(trial, 500, len(trial), full & ~affected)
                if any(any(r[9:12]) for r in trial[500:]):
                    raise ValueError('Table or child on blocked tile')
            if any(not r[9] or r[10:12] != (2, 2) for r in cleared[500:]):
                raise ValueError('Missing table or detached child')
        print(f'{lab} state {state}, {bin(affected).count("1")} hidden, {bin(full).count("1")} restored')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
