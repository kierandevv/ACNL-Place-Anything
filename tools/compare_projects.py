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


def compare_sitting(root):
    """Check public bench interaction with and without restored displays."""
    for i, name in enumerate('UVYZ'):
        folder = root / f'azdense{name}/user/sdmc/Vapecord'
        for control in (1867, 1869):
            ref, live = (read(folder/f'Pa{run}.bin', 1280) for run in (control, control+1))
            kind = (0xa8 if control == 1867 else 0xac) + i
            mask = MASKS[i] & ~0x80
            if any(r[5] for r in ref) or any(r[5] != mask for r in live[63:]):
                raise ValueError(f'{kind:02X} wrong display coverage')
            differences = []
            for j in range(4):
                start = 320*j
                reference = ref[start:start+320]
                trial = live[start:start+320]
                item = 0x2064 if kind in (0xaa, 0xaf) else 0x2065
                x = 1360 + 32*(j%2)
                for t, row in enumerate(trial):
                    other = reference[t]
                    stick = 0x40000000 if 40 <= t < 84 else 0x80000000 if 210 <= t < 230 else 0
                    if row[3] != stick:
                        raise ValueError(f'{kind:02X} run {j} unexpected input at {t}')
                    if row[:5] != other[:5] or row[6:9] != other[6:9] or row[11:] != other[11:]:
                        raise ValueError(f'{kind:02X} run {j} difference at {t}')
                    if row[0] != j or row[2] != i+1 or row[8] != item:
                        raise ValueError(f'{kind:02X} wrong seat or trial')
                for t, z, clip, action in ((40, 1080, 12, 6), (150, 1015, 174, 124),
                                           (319, 1039, 12, 6)):
                    r = trial[t]
                    pos = struct.unpack('<3f', struct.pack('<3I', *r[11:14]))
                    if pos != (x, 112, z) or r[4] != clip or r[15] != action:
                        raise ValueError(f'{kind:02X} failed approach or landing at {t}')
                if trial[65][4] != 171 or trial[213][4] != 175:
                    raise ValueError('Missing entry or exit')
                expected = 0x1000959 if item == 0x2064 else 0x1000957
                for cue, onset in ((expected, 80), (0x1000958, 213)):
                    ends = []
                    for frames in (reference, trial):
                        times = [t for t, r in enumerate(frames) for value in r[9:11] if value == cue]
                        if not times or times != list(range(onset, times[-1]+1)):
                            raise ValueError(f'{kind:02X} missing or interrupted cue {cue:X}')
                        ends.append(times[-1])
                    if ends[0] != ends[1]:
                        differences.append((j, hex(cue), *ends))
                for frames in (reference, trial):
                    if any(v not in (0, expected, 0x1000958) for r in frames for v in r[9:11]):
                        raise ValueError('Unexpected bench cue')
            if differences:
                print(f'{kind:02X} last active sample differences (trial, cue, control, loaded) {differences}')
            print(f'{kind:02X} matched movement and cue starts on four approaches and exits with {mask.bit_count()} displays')


def bench_path(rows, index, item, keys, cues, poses):
    trial = rows[index*360:(index+1)*360]
    for t, row in enumerate(trial):
        key = keys[0] if 40 <= t < 84 else keys[1] if 210 <= t < 226 else keys[2] if 280 <= t < 293 else 0
        if row[0] != index or row[3] != key or row[8] != item:
            raise ValueError(f'Bench trial {index} wrong input or actor at {t}')
    starts = [(t, r[k]) for t, r in enumerate(trial) for k in (6, 7, 9, 10)
              if r[k] and (not t or r[k] != trial[t-1][k])]
    if starts != cues:
        raise ValueError(f'Bench trial {index} wrong sound starts {starts}')
    for t, clip, action, x, z in poses:
        r = trial[t]
        pos = struct.unpack('<3f', struct.pack('<3I', *r[11:14]))
        if (r[4], r[15]) != (clip, action) or pos != (x, 112, z):
            raise ValueError(f'Bench trial {index} wrong pose at {t}')
    return trial


def check_refusal(trial, blocked):
    if (trial[212][4], trial[212][15], trial[249][4]) != (178, 127, 174):
        raise ValueError('Expected refusal and return to the seated pose')
    for row in trial[210:]:
        x, _, z = struct.unpack('<3f', struct.pack('<3I', *row[11:14]))
        if (int(x//32), int(z//32)) == blocked:
            raise ValueError('Player entered the occupied landing tile')


def compare_exits(root):
    north, east, south, west = 0x40000000, 0x10000000, 0x80000000, 0x20000000
    for i, name in enumerate('UVYZ'):
        folder = root / f'azdense{name}/user/sdmc/Vapecord'
        for run in (1871, 1874):
            control, side, front = (read(folder/f'Pa{n}.bin', 1440) for n in range(run, run+3))
            kind = (0xa8 if run == 1871 else 0xac) + i
            item = 0x2064 if kind in (0xaa, 0xaf) else 0x2065
            entry = 0x1000959 if item == 0x2064 else 0x1000957
            if (any(r[2] != i+1 for rows in (control, side, front) for r in rows) or
                    any(r[5] for r in control) or any(r[5] != (MASKS[i] & ~0x80) for r in side[63:]) or
                    any(r[5] != MASKS[i] for r in front[80:])):
                raise ValueError(f'{kind:02X} incorrect display coverage')
            for j in (0, 1):
                x = 1360+32*j
                args = ((north, east if j else west, south),
                        [(80, entry), (212, 0x1000954), (228, 0x1000958)],
                        [(150, 174, 124, x, 1015), (255, 12, 6, 1424 if j else 1328, 1008)])
                ref = bench_path(control, j, item, *args)
                if not j:
                    live = bench_path(side, j, item, *args)
                    # At 280 the player starts a separate walk past adjacent furniture.
                    if any(a[4] != b[4] or a[11:] != b[11:] for a, b in zip(ref[:280], live)):
                        raise ValueError('Clear west exit diverged')
                bench_path(control, 2+j, item, (west if j else east, south, south),
                           [(69, entry), (213, 0x1000958)],
                           [(150, 174, 124, x, 1015), (255, 12, 6, x, 1039)])
            left = bench_path(side, 2, item, (east, south, south), [(69, entry), (213, 0x1000958)],
                              [(150, 174, 124, 1360, 1015), (255, 12, 6, 1360, 1039)])
            if any(a[4] != b[4] or a[11:] != b[11:] for a, b in zip(control[720:1080], left)):
                raise ValueError('West approach diverged')
            for j in (1, 3):
                trial = bench_path(side, j, item, (north, east, south),
                                   [(80, entry), (211, 0x1000547), (283, 0x1000958)],
                                   [(150, 174, 124, 1392, 1015), (260, 174, 124, 1392, 1015),
                                    (340, 12, 6, 1392, 1039)])
                check_refusal(trial, (44, 31))
            for j in range(4):
                trial = bench_path(front, j, item, (west, south, east),
                                   [(69, entry), (211, 0x1000547), (282, 0x1000954), (298, 0x1000958)],
                                   [(150, 174, 124, 1392, 983), (260, 174, 124, 1392, 983),
                                    (340, 12, 6, 1424, 976)])
                check_refusal(trial, (43, 31))
                if trial[283][4] != 177:
                    raise ValueError('Missing side retry')
            print(f'{kind:02X} clear routes, two blocked side exits and four blocked front exits passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--exits', action='store_true', help='Compare R1871-76 blocked bench exits')
    mode.add_argument('--sitting', action='store_true', help='Compare R1867-70 public bench entry and exit')
    mode.add_argument('--seats', action='store_true', help='Check R1858-65 native seats and walls')
    args = parser.parse_args()
    if args.exits:
        compare_exits(args.root)
    elif args.sitting:
        compare_sitting(args.root)
    elif args.seats:
        check_public_seats(args.root)
    else:
        compare(args.root)
