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


def check_trial(rows, item, width, group, index, *, persistent=False):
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
    if rows[0][4:6] != (12, 32768) or rows[2][4] != 159 or (not persistent and rows[0][13]):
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


def interrupted_switch(root):
    """Retain the original 2AC3 failure, including later attempts in dialogue."""
    home, town = (read(path(root, lab, 2000), 6860) for lab in 'YZ')
    mismatches = []
    for i in range(36):
        t = 272+i*180
        a, b = home[t:t+140], town[t:t+140]
        check_trial(a, 0x2ac3, 9, 0, i, persistent=True)
        if i < 11:
            check_trial(b, 0x2ac3, 9, 0, i, persistent=True)
        error, state, motion = results(a, b)
        if state or motion or error > .001:
            mismatches.append(i)
    if (mismatches != list(range(11, 36)) or town[2252][3:5] != (6, 12)
            or town[2252][15] != 1 or any(r[3:5] != (15, 12) for r in town[2253:2392])):
        raise ValueError('Unexpected R2000 interruption')
    print('R2000 Z trial 11 interrupted before reach, 25 affected windows retained')


def switch_dispatch(root):
    """Check the input owner on the contested 2AC3 reach in the controlled runs."""
    reference = read(path(root, 'Y', 2000), 6860)[2252:2392]
    for lab in '0123':
        trial = read(path(root, lab, 2003), 2600)[2252:2392]
        if (trial[0][3:5] != (6, 12) or not trial[0][9] or
                any(r[0] != 0x2ac3 or r[2] != 0x7ffe or r[9] != trial[0][9] or
                    r[12] != 2 or r[15] != int(t < 9) for t, r in enumerate(trial))):
            raise ValueError('Unexpected dispatch setup')
        if lab in '13':
            # Only profile 3 retained the original approach after NPC contact.
            if lab == '3' and position(trial[0]) != (0, 31.5):
                raise ValueError('Changed approach in dialogue control')
            if any(r[3:5] != (15, 12) or r[14] & 2 or r[13] for r in trial[1:]):
                raise ValueError('Unexpected switch during dialogue')
        else:
            check_trial(trial, 0x2ac3, 9, 0, 11, persistent=True)
            error, state, motion = results(reference, trial)
            if not trial[1][14] & 2 or error > .001 or state or motion:
                raise ValueError('Unexpected switch dispatch')


def switches(root, run, group, width):
    """Compare persistent switches without assuming the state resets after a tap."""
    # Use an independent indoor cradle reference for the contact decision.
    ref_lab, ref_run = (('CY'[group], 1767) if width == 5 else ('BD'[group], 1772))
    reference = read(path(root, ref_lab, ref_run), 6860)
    for pair, item in enumerate((0x2f28, 0x2c40, 0x2c2a, 0x2ac3)):
        labs = LABS[2*pair:2*pair+2]
        # A single missed toggle affects every subsequent comparison.
        # Replay the complete outdoor sequence from the original state.
        replay = run == 2000 and labs == 'YZ'
        room = read(path(root, labs[0], run), 6860)
        town = read(path(root, labs[1], 2002 if replay else run), 6860)
        for rows in (room, town):
            actor = rows[138][9]
            if (not actor or rows[-1][9] or rows[120][15] != 1 or rows[6758][15] != 2048 or
                    any(r[2] != (0x7ffe if 138 <= t < 6759 else item) for t, r in enumerate(rows)) or
                    any(r[9] != actor for r in rows[138:6759])):
                raise ValueError(f'Failed Display or pickup in R{run} {item:04X}')
        peak = changes = 0
        for i in range(36):
            t = 272+i*180
            a, b = room[t:t+140], town[t:t+140]
            for trial in a, b:
                check_trial(trial, item, width, group, i, persistent=True)
            error, state, motion = results(a, b)
            if state or motion or error > .001:
                raise ValueError(f'R{run} {item:04X} trial {i}: {error=} {state=} {motion=}')
            if replay and not b[1][14] & 2:
                raise ValueError(f'Missing switch dispatch in R2002 trial {i}')
            control = reference[t:t+140]
            check_trial(control, 0x2b39, width, group, i)
            triggered = any(r[13] != a[0][13] for r in a)
            if (triggered != any(r[13] for r in control) or
                    (triggered and next(j for j, r in enumerate(a) if r[13] != a[0][13]) != width+1)):
                raise ValueError(f'Unexpected indoor contact for {item:04X} trial {i}')
            changes += triggered
            peak = max(peak, error)
        if not 0 < changes < 36:
            raise ValueError(f'Missing positive or negative controls for {item:04X}')
        print(run, f'{item:04X}', 'state changes', changes, 'peak error', peak)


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
    interrupted_switch(root)
    switch_dispatch(root)
    for run, width in ((1998, 5), (2000, 9)):
        for group in range(2):
            switches(root, run+group, group, width)
    stationary(root, 1773)
    stationary(root, 1775)
    competing(root, False, stream_run=1774)
