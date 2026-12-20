"""Check rapid lamp inputs in the private EUR WA Azahar profiles."""
import argparse
from pathlib import Path

from check_table_lights import ROW, pair, point, verify_recovery


def check(root, run, bits):
    lab = 'ABCD'[bits]
    seed = 'UVYZ'[bits]
    verify_recovery(root, run, lab, root/f'double2858{seed}', *pair(root, bits), count=3)
    trace = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(trace.read_bytes()) if r[3] < 1650]
    if [r[3] for r in rows] != list(range(1650)):
        raise ValueError(f'{trace} incomplete test')
    changes, resumes, jumps, duplicate = [], [], [], []
    ranges = {1296: 100*(bits & 1), 1328: 100*(bits >> 1)}
    interrupted = run == 2866 and lab == 'B'
    for t in range(200, 1500):
        r, prev = rows[t], rows[t-1]
        if (r[:3] != (bits+4, rows[0][1]+t, 0) or not all(r[k] for k in (10, 17, 18, 20, 54))
                or r[17] == r[18] or r[8] != r[18] or r[27] != 0x29f0):
            raise ValueError(f'{trace} actors or lights at {t}')
        phase, offset = divmod(t-260, 150)
        gap = 8+phase%4
        held = 0 <= phase < 8 and offset < gap*10 and offset%gap < 2
        if r[4] != held:
            raise ValueError(f'{trace} input at {t}')
        for k in (24, 44):
            if r[k] != prev[k]:
                changes.append((t, k))
        active = []
        visible = []
        measured = {}
        for flag, pos, end in ((32, 33, 36), (51, 57, 52)):
            last, now = point(prev, end)[0], point(r, end)[0]
            if now != min(100, max(0, last+(10 if r[flag] else -10))):
                raise ValueError(f'{trace} range at {t}')
            if now:
                visible.append(point(r, pos))
                measured[point(r, pos)[0]] = now
                if last and point(prev, pos) != point(r, pos):
                    jumps.append(t)
            if r[flag]:
                active.append(point(r, pos))
                if last and not prev[flag]:
                    resumes.append(t)
        if len(set(visible)) != len(visible):
            duplicate.append(t)
        expected = [(x, 160, 944) for x, k in ((1296, 24), (1328, 44)) if r[k]]
        if sorted(active) != expected:
            raise ValueError(f'{trace} active points at {t}')
        for x, k in ((1296, 24), (1328, 44)):
            ranges[x] = min(100, max(0, ranges[x]+(10 if r[k] else -10)))
            if run != 2865 and measured.get(x, 0) != ranges[x]:
                raise ValueError(f'{trace} discontinuous range at {x}, update {t}')
    expected_changes = [(263+150*p+(8+p%4)*i, 24 if p>=4 and i%2 else 44)
                        for p in range(8) for i in range(10)]
    if interrupted:
        # Wisp appears on the captured top screen at update 255.
        if rows[260][30] != 15 or rows[274][30] != 6:
            raise ValueError('Unexpected dialogue window')
        expected_changes = expected_changes[4:]
    if changes != expected_changes:
        raise ValueError(f'{trace} unexpected power changes {changes}')
    if duplicate != ([271] if run == 2865 and bits == 2 else []):
        raise ValueError(f'{trace} duplicate fade {duplicate}')
    if jumps != ([879] if run == 2865 and bits == 3 else []):
        raise ValueError(f'{trace} moved while fading {jumps}')
    clips = [(t, rows[t][31]) for t in range(201, 1650) if rows[t][31] != rows[t-1][31]]
    reaches = [event for t, _ in changes for event in ((t-1, 159), (t+5, 12))]
    if clips != reaches+[(1522, 166), (1552, 12)]:
        raise ValueError(f'{trace} player clip timing')
    for t in range(1500, 1650):
        r = rows[t]
        empty = 0xfffc if t < 1524 else 0xfff8
        if (bool(r[20]) != (t < 1531) or not r[54] or r[48:51] != (0, empty, 0x2c7e)
                or r[44] != bits >> 1):
            raise ValueError(f'{trace} lantern pickup at {t}')
    print(run, lab, 'switches', len(changes), 'resumes', len(resumes),
          'duplicates', duplicate, 'jumps', jumps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    for run in (2865, 2866, 2867, 2868):
        for bits in ((1,) if run == 2867 else range(4)):
            check(args.root, run, bits)


if __name__ == '__main__':
    main()
