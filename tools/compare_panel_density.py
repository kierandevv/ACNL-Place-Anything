"""Audit experimental EUR WA bank routing and placement pressure in private Azahar traces."""
import argparse
from pathlib import Path

from compare_display import ROW
from compare_eject import read
import check_layout as layout


def audit(rows, count, mounted, doors):
    # The driver reuses a disposable pocket. A refusal must keep the
    # exact item until the next injection, even under model pressure.
    for slot in range(32):
        trial = rows[260*slot:260*(slot+1)]
        item = trial[0][0]
        if (trial[0][2] != item or any(r[12] != 32 for r in trial)
                or (not mounted and item != 0x2d42)
                or (mounted and not slot % 2 and item != 0x2fe3)):
            raise ValueError(f'Bad fixture at slot {slot}')
        expected = 0x7ffe if slot < count else item
        if any(r[2] != expected for r in trial[170:]):
            raise ValueError(f'Unexpected pocket at slot {slot}')
    for t in (8520, 9570):
        if rows[t][4] != count:
            raise ValueError(f'Expected {count} ready at {t}, got {rows[t][4]}')
    for t in (8790, 9390):
        if any(rows[t][3:7]):
            raise ValueError(f'Failed to clear cluster at {t}')
    if mounted and count == 32:
        for t in (8520, 9170, 9570):
            if rows[t][3:7] != (32, 32, 16, 16):
                raise ValueError(f'Incomplete panel set at {t}')
            if rows[t][8] < 128*1024:
                raise ValueError(f'Stage reserve at {t}')
    if doors:
        for visit in range(3):
            t = 9900+400*visit
            if rows[t][11] != visit+1 or rows[t][3:7] != (32, 32, 16, 16):
                raise ValueError(f'House visit {visit+1} failed')
    return rows[9170][4]


def cushion_returns(directory):
    rows = read(directory/'Pa1254.bin', 15920)
    counts = [0, 0, 0]
    for start in range(8520, 15920, 370):
        if any(rows[start+139][3:7]):
            raise ValueError(f'Cluster still active before return at {start}')
        end = rows[start+369]
        if end[11] not in (0, 1) or (end[4] != 32 and not end[11]):
            raise ValueError(f'Unexplained control delay at {start}')
        counts[0] += end[11]
        counts[1] += end[4] < 32
        counts[2] += end[3] < 32
    return counts


def replacements(directory, mixed):
    for v, passed in ((1256, 2 if mixed else 3), (1258, 13 if mixed else 14), (1260, 16)):
        rows = read(directory/f'Pa{v}.bin', 9600)
        for i in range(min(passed+1, 16)):
            taken, end = rows[600*i+300], rows[600*i+599]
            if taken[0] != taken[2] or taken[3:7] != (31, 31, 16, 15):
                raise ValueError(f'R{v} pickup {i} failed')
            if i == passed:
                if end[2] != taken[0] or end[7] >= 96000 or end[4] != 31:
                    raise ValueError(f'R{v} refusal {i} lost item or wrong limit')
            elif end[2] != 0x7ffe or end[3:7] != (32, 32, 16, 16):
                raise ValueError(f'R{v} Display {i} failed')


def reordered(directory, stock):
    rows = read(directory/'Pa1264.bin', 24500)
    order = list(reversed(range(16))) + [(i*7+5) % 16 for i in range(16)] + list(range(16))
    for i, index in enumerate(order):
        expected = stock[260*(2*index+1)][0]
        picked, end = rows[500*i+210], rows[500*i+499]
        if picked[0] != expected or picked[2] != expected or picked[3:7] != (31, 31, 16, 15):
            raise ValueError(f'R1264 pickup {i} failed')
        if end[2] != 0x7ffe or end[3:7] != (32, 32, 16, 16) or end[7] < 96000:
            raise ValueError(f'R1264 replacement {i} failed')
    if rows[-1][0] != 24260:
        raise ValueError('Missing save request')
    restart = list(ROW.iter_unpack((directory/'Pa1265.bin').read_bytes()))
    if len(restart) != 1200 or any(r[1] != i+9600 for i, r in enumerate(restart)):
        raise ValueError('Incomplete post-replacement restart')
    for visit in range(3):
        end = restart[400*visit+399]
        if end[11] != visit+1 or end[2:7] != (0x7ffe, 32, 32, 16, 16) or end[8] < 128*1024:
            raise ValueError(f'Post-replacement house visit {visit+1} failed')


def cold_saves(directory, snapshots, profile):
    replacements(directory, int(profile) >= 2)
    combined = read(directory/'Pa1288.bin', 11200)
    for i in range(16):
        picked, end = combined[500*i+210], combined[500*i+499]
        if (picked[2] != picked[0] or picked[3:7] != (31, 31, 16, 15)
                or end[2:7] != (0x7ffe, 32, 32, 16, 16)):
            raise ValueError(f'R1288 replacement {i}')
    for i, end in enumerate(combined[8399::400], 1):
        if (end[11] != i or end[3:7] != (32, 32, 16, 16)
                or end[8] < 128*1024 or end[9:11] != (256*1024, 256*1024)):
            raise ValueError(f'R1288 house return {i}')
    rows = read(directory/'Pa1250.bin', 11000)
    audit(rows, 32, True, True)
    reordered(directory, rows)
    restart = list(ROW.iter_unpack((directory/'Pa1251.bin').read_bytes()))
    if len(restart) != 2680 or any(r[1] != i+8320 for i, r in enumerate(restart)):
        raise ValueError('Incomplete cold start')
    audit(rows[:8320]+restart, 32, True, True)
    for run in (rows, restart):
        if run[-1][0] != 10760 or run[-1][2] != 0x7ffe:
            raise ValueError('Save did not start with an empty test pocket')

    expected = {}
    parents = {}
    for i in range(16):
        shelf = 159-2*i
        tile = (40, 43, 39, 44)[i % 4], 25+2*(i//4)
        expected[shelf] = (0x2fe3, *tile, 0, 0, 0)
        expected[shelf-1] = (rows[260*(2*i+1)][0], *tile, 0, 0, 0)
        parents[shelf-1] = shelf

    previous = None
    for v in ('1250', '1251', '1262', '1264'):
        folder = snapshots/profile/v
        garden = folder/'garden_plus.dat'
        layout.audit(garden, folder, 1, 32, True)
        data = garden.read_bytes()
        key = layout.fingerprint(data[0x5646:0x5646+44])
        commits = []
        for slot in range(2):
            raw = (folder/f'Outdoor-{key:08X}-{slot}.bin').read_bytes()
            commits.append((*layout.decode(raw, key, slot), layout.supports(raw)))
        current = max(commits)
        advanced = v == '1264' or (v == '1262' and int(profile) < 2)
        if current[1:] != (expected, parents) or (previous and current[0] != previous[0]+advanced):
            raise ValueError('Changed slot, item, support or generation')
        previous = current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    parser.add_argument('--cold', type=Path, nargs=5, metavar=('SAVES', 'P0', 'P1', 'P2', 'P3'))
    args = parser.parse_args()
    if args.cold:
        for i, path in enumerate(args.cold[1:]):
            cold_saves(path, args.cold[0], str(i))
    paths = dict(zip('ABCDUVYZ', args.profiles))
    for n in 'UVYZ':
        npc, late, blocked = cushion_returns(paths[n])
        print(f'R1254 {n} NPC deferrals {npc}, late {late}, still waiting for admission {blocked}')
    for run in (1243, 1244, 1247, 1248):
        for n in ('UVYZ' if run == 1244 else 'ABCD'):
            rows = read(paths[n]/f'Pa{run}.bin', 10760 if run == 1248 else 9660)
            count = (24 if n in 'AB' else 25) if run == 1243 else 32
            first = audit(rows, count, run != 1244, run == 1248)
            print(f'R{run} {n} ready {count}, first return {first}, stage opening {rows[8520][8]}')


if __name__ == '__main__':
    main()
