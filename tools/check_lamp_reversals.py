"""Check rapid lamp inputs in the private EUR WA Azahar profiles."""
import argparse
from pathlib import Path

from check_table_lights import marked_frames, ROW, pair, point, verify_recovery


def check_tint(rows, run, bits):
    mixed, relocated = 0, 0
    for r in rows[200:1500]:
        yellow = []
        for flag, pos, rgb, end in ((32, 33, 38, 36), (51, 57, 60, 52)):
            if not r[flag]:
                continue
            red, green, blue = point(r, rgb)
            if red > blue+.001:
                yellow.append(flag)
                mixed += blue > .001
                relocated += point(r, pos) != (1296, 160, 912)
                if run != 2869 and (point(r, end)[0] != 100 or abs(red-green) > 1e-6):
                    raise ValueError(f'Yellow light dropped at {r[3]}')
        if len(yellow) != 1 or r[32]+r[51] != 1+bool(r[24] or r[44]):
            raise ValueError(f'Missing source at {r[3]}')
    expected = (8, 198, 8, 63)[bits] if run == 2869 else 0
    if mixed != expected or relocated != expected:
        raise ValueError(f'{run} {bits} mixed {mixed} relocated {relocated}')


def screen(root, run, lab, ffmpeg):
    ticks = range(410, 510)
    import numpy as np

    notices, snow, changes = [], [], []
    last = None
    for t, frame in marked_frames(root/f'azdense{lab}/turn{run}.mkv', ffmpeg, ticks):
        notices.append(int((frame[90:230, 286:394].min(axis=2) > 220).sum()))
        snow.append(frame[118:128, 114:147, 1].mean())
        # Sample both sides of the resident, excluding arms and the HUD.
        sides = np.concatenate((frame[100:144, 85:160], frame[100:144, 216:285]), axis=1)
        if last is not None:
            changes.append(np.abs(sides-last).mean())
        last = sides.astype(float)
    if (run == 2869 and min(notices) < 1000) or (run >= 2871 and max(notices) > 5):
        raise ValueError(f'{run} {lab} switch notification crop')
    if run == 2871 and (min(snow) < 140 or max(snow) > 146):
        raise ValueError(f'{run} {lab} unexpected snow brightness')
    jump = max(abs(a-b) for a, b in zip(snow, snow[1:]))
    if run == 2876 and (jump > 2.1 or max(changes) > 4.2):
        raise ValueError(f'{run} {lab} rendered handoff')
    print(run, lab, 'green step', round(jump, 3), 'peak mean RGB step', round(max(changes), 3))


def check(root, run, bits):
    lab = 'ABCD'[bits]
    seed = 'UVYZ'[bits]
    trio = run >= 2869
    folder = 'trio2861' if trio else 'double2858'
    verify_recovery(root, run, lab, root/(folder+seed), *pair(root, bits, trio), count=3+trio)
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
        if trio:
            continue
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
    if trio:
        check_tint(rows, run, bits)
        if run >= 2872:
            for t in range(201, 1500):
                for pos, end in ((33, 36), (57, 52)):
                    prev, cur = rows[t-1], rows[t]
                    if point(prev, end)[0] and point(cur, end)[0]:
                        step = sum((a-b)**2 for a, b in zip(point(prev, pos), point(cur, pos)))
                        if step > 4.001**2:
                            raise ValueError(f'{trace} shared point jump at {t}')
    if changes != expected_changes:
        raise ValueError(f'{trace} unexpected power changes {changes}')
    if duplicate != ([271] if run == 2865 and bits == 2 else []):
        raise ValueError(f'{trace} duplicate fade {duplicate}')
    if not trio and jumps != ([879] if run == 2865 and bits == 3 else []):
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
          'duplicates', duplicate, 'position changes', len(jumps))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for run in (2865, 2866, 2867, 2868, 2869, 2871, 2872, 2874, 2876):
        for bits in ((1,) if run == 2867 else range(4)):
            check(args.root, run, bits)
            if run >= 2869 and bits in (1, 3):
                screen(args.root, run, 'ABCD'[bits], args.ffmpeg)


if __name__ == '__main__':
    main()
