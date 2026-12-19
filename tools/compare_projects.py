"""Check EUR WA public works, furniture recovery and native seating captures."""
import argparse
import struct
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


def check_public_seats(root):
    """Compare native structure masks and actor reservations in disposable towns."""
    worker = struct.Struct('<6I')
    for i, name in enumerate('UVYZ'):
        folder = root / f'azdense{name}/user/sdmc/Vapecord'
        for run in range(1858, 1866):
            cycles = run == 1865
            rows = read(folder/f'Pa{run}.bin', 2400 if cycles else 1200)
            near = ((500, 800), (1400, 1700), (2300, 2400)) if cycles else ((500, 1200),)
            if cycles:
                expect(rows, 1000, 1100, 0)
                expect(rows, 1900, 2000, 0)
            pair = run in (1858, 1863)
            fountain = pair and i % 2 == 0
            multi = run in (1862, 1864, 1865)
            kind = 0xb7 if fountain else 0xa8
            if not pair:
                kind += i + 4*(run == 1861)
            entry = 0xfc if multi else kind | (42 << 16) | ((30 if fountain else 29) << 24)
            if any(r[3] != entry or r[4] != (50 if multi else 51) or r[5] != 0xfc or r[15] for r in rows):
                raise ValueError(f'R{run} {name} wrong structure, project or input')
            walls = 0x3000 if pair or i%2 else 0x180
            if multi or fountain:
                walls = 0 if multi else 0x39ce
            if any(r[7] != walls or r[12] & walls for r in rows[500::100]):
                raise ValueError(f'R{run} {name} wrong wall mask or placement allowed')
            baseline = run == 1859 or (run == 1858 and not fountain)
            available = 36 if run >= 1864 else 33
            seats = (2, 3, 1, 4)[i] if multi else 1
            if baseline:
                expect(rows, 500, 1200, 0)
            elif multi:
                remaining = min(MASKS[i].bit_count(), available - seats)
                for first, last in near:
                    if any(r[0] != remaining or r[6].bit_count() != remaining or
                           r[6] & ~MASKS[i] for r in rows[first:last]):
                        raise ValueError('Unexpected multi-bench display count')
            else:
                affected = 0x14c if fountain and i == 2 else 0x40
                expect(rows, 500, 1200, MASKS[i] & ~affected)
                if any(r[8] != (0x44 if affected == 0x14c else 0x40) for r in rows[500:]):
                    raise ValueError('Incorrect dormant group')
            if run == 1858 or fountain:
                continue
            samples = list(worker.iter_unpack((folder/f'Workers{run}.bin').read_bytes()))
            if len(samples) != 38*(len(rows)//100):
                raise ValueError('Incomplete work pool trace')
            for t in range(500, len(rows), 100):
                start = t//100*38
                actors = [a for a in samples[start:start+38] if a[0]]
                native = [a for a in actors if a[1] == 0x8ea738 and a[2] in (0x2064, 0x2065) and a[3] == 2]
                blocks = {a[4] for a in actors}
                if (len(native) != seats or len(actors) != seats+rows[t][0] or
                        len(blocks) != len(actors) or any(b%2944 or b >= available*2944 for b in blocks)):
                    raise ValueError(f'R{run} {name} native seat or work block mismatch')
            if i >= 2 and not baseline:
                for first, last in near:
                    if any(not r[9] or r[10:12] != (2, 2) for r in rows[first:last]):
                        raise ValueError('Broken table link beside bench')
            print(f'R{run} {name} seats {seats}, displays {rows[-1][0]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--seats', action='store_true', help='Check R1858-65 native seats and walls')
    args = parser.parse_args()
    if args.seats:
        check_public_seats(args.root)
    else:
        compare(args.root)
