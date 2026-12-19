"""Replay changes in player position and facing during a furniture reach."""
from pathlib import Path
import sys

from compare_reach import position
from compare_reach_blocks import compare as competing
from compare_turn_pickup import read

BEFORE = (31, 31.5, 31, 31, 31, 31, 31.25, 31, 31, 31.5, 31, 31)
AFTER = (31.5, 31, 32, 33, 31, 31, 31.25, 31.25, 31, 33, 31, 31)
SIDE = (0, 0, 0, 0, 10, 15, .5, .25, -10, 0, 0, 0)
GAPS = (.18, .20, .24, .26, .31, .32)
LABS = 'ABCDUVYZ'


def path(root, lab, run):
    return root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'


def results(a, b):
    error = max(abs(p-q) for x, y in zip(a, b, strict=True)
                for p, q in zip(position(x), position(y)))
    state = any(x[13] != y[13] for x, y in zip(a, b))
    motion = any(x[4:6] != y[4:6] for x, y in zip(a, b))
    return error, state, motion


def baseline(root):
    mismatches = switches = 0
    for col, lab in enumerate(LABS[::2]):
        a, b = (read(path(root, n, 1767), 6860) for n in (lab, LABS[2*col+1]))
        for i in range(36):
            t = 272+i*180
            room, town = a[t:t+140], b[t:t+140]
            for trial in room, town:
                check_trial(trial, 0x2b39 if col%2 else 0x2b22, 5, col//2, i)
            error, state, motion = results(room, town)
            switches += state
            mismatches += state or motion or error > .001
    if (mismatches, switches) != (116, 60):
        raise ValueError(f'Unexpected original differences {mismatches}, {switches}')


def check_trial(rows, item, width, group, index):
    case, delay = divmod(index, 6)
    delay += 1
    if group < 2:
        case += group*6
        initial = BEFORE[case]
        target = SIDE[case], AFTER[case]
        yaw = (16384, 0)[case-10] if case >= 10 else 32768
    else:
        initial = 31 if group == 2 else 31.5
        target = 0, 31+GAPS[case]
        yaw = 32768
    if rows[0][4:6] != (12, 32768) or rows[2][4] != 159 or rows[0][13]:
        raise ValueError('Missing fresh reach')
    for t, expected, heading in ((0, (0, initial), 32768), (delay, target, yaw)):
        if (rows[t][5] != heading or
                any(abs(x-y) > .0001 for x, y in zip(position(rows[t]), expected))):
            raise ValueError(f'Wrong approach or correction at +{t}')
    for t, r in enumerate(rows):
        if (r[0] != item or r[2] != 0x7ffe or not r[9] or r[9] != rows[0][9]
                or r[6:8] != rows[0][6:8] or r[8] or r[12] != 2
                or r[15] != int(t < width)):
            raise ValueError(f'Invalid actor, inventory or input at +{t}')


def compare(root, run, width):
    peak = 0
    failures = []
    activations = 0
    for col, lab in enumerate(LABS):
        ref = ('ACUYACBD' if width == 5 else 'ABCDUYVZ')[col]
        source = (1767 if width == 5 else 1772) if col < 4 else 1768
        item = 0x2b39 if col % 2 else 0x2b22
        traces = [read(path(root, n, v), 6860) for n, v in ((ref, source), (lab, run))]
        for rows in traces:
            if rows[0][2] != item or rows[-1][2] != item or rows[-1][9]:
                raise ValueError('Missing Display or pickup')
        for i in range(36):
            t = 272+i*180
            a, b = (r[t:t+140] for r in traces)
            for trial in (a, b):
                check_trial(trial, item, width, col//2, i)
            activations += any(r[13] for r in a)
            error, state, motion = results(a, b)
            peak = max(peak, error)
            if error > .001 or state or motion:
                failures.append((lab, i))
    print(run, 'activations', activations, 'peak', peak, 'failures', failures)
    if failures or not 0 < activations < 288:
        raise ValueError('Unexpected reach result')


def stationary(root, run):
    differences = {}
    for i, lab in enumerate(LABS):
        baseline = read(path(root, 'A' if i < 4 else 'C', 445), 29180)
        current = read(path(root, lab, run), 7580)
        for j in range(40):
            t = 272+j*180
            start = t+(i%4)*7200
            changed = set()
            for a, b in zip(baseline[start:start+140], current[t:t+140], strict=True):
                if not b[9]:
                    raise ValueError(f'Missing actor in {lab} case {j}')
                changed.update(k for k in (0, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 15)
                               if a[k] != b[k])
            if changed:
                differences[lab, j] = changed
    print(run, 'stationary differences', differences)
    expected = {}
    if run == 1773:
        # Preserve the interrupted recording separately from the full replay.
        expected['V', 12] = {10}
        for case in (13, 14, 22, 23, 25, 27, 29, 35, 37, 39):
            extra = {13} if case in (13, 14) else {3, 4} if case in (27, 29, 37) else set()
            expected['V', case] = {10, 11} | extra
    if differences != expected:
        raise ValueError('Unexpected stationary differences')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    baseline(root)
    compare(root, 1770, 5)
    compare(root, 1771, 9)
    stationary(root, 1773)
    stationary(root, 1775)
    competing(root, False, stream_run=1774)
