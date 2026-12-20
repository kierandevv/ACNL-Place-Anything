"""Validate no-TV Save and Continue pressure controls for the late TV trials."""
from itertools import groupby
from pathlib import Path
import sys

from check_continue_walk import ROW, check, check_files, compare_positions, expected, pos
from check_snow_route import path

# Model refusals and removals on the original visit, then after Continue.
CASES = {
    2690: {'D': (6, 6, 12, 11), 'Z': (0, 0, 9, 8)},
    2691: {'D': (8, 7, 31, 25), 'Z': (0, 0, 14, 14)},
    2692: {'D': (8, 7, 31, 25), 'Z': (20, 18, 9, 8)},
    2693: {'D': (22, 19, 20, 17), 'Z': (0, 0, 14, 14)},
    2694: {'D': (1, 1, 11, 11), 'Z': (0, 0, 14, 14)},
    2695: {'D': (15, 13, 11, 11), 'Z': (0, 0, 14, 14)},
    2696: {'D': (1, 1, 17, 15), 'Z': (0, 0, 9, 8)},
    2697: {'D': (1, 1, 11, 11), 'Z': (0, 0, 14, 14)},
    2698: {'D': (1, 1, 11, 11), 'Z': (0, 0, 9, 8)},
    2702: {'D': (1, 1, 25, 24), 'Z': (0, 0, 9, 8)},
    2703: {'D': (8, 7, 11, 11), 'Z': (0, 0, 9, 8)},
    2704: {'D': (0, 0, 11, 11), 'Z': (0, 0, 9, 8)},
    2705: {'D': (0, 0, 11, 11), 'Z': (0, 0, 9, 8)},
    2711: {},
    2712: {'D': (0, 0, 11, 11), 'Z': (0, 0, 9, 8)},
    2713: {'D': (0, 0, 14, 13)},
    2714: {'D': (0, 0, 11, 11)},
    2716: {},
    2717: {'D': (0, 0, 11, 11)},
    2718: {},
    2719: {},
    2720: {},
    2724: {},
    2728: {},
    2732: {},
}


def verify(root, run, town):
    mode = 'ABCDUVYZ'.index(town)
    if (run, town) in ((2714, 'Z'), (2716, 'D')):
        files, inv, _, _ = expected(root/f'open2269{town}', mode, True,
                                    pickup=33 if run == 2716 else None)
        check_files(root/f'mount{run}{town}/post', files, inv)
        trace = list(ROW.iter_unpack(path(root, run, town, 'Pa').read_bytes()))
        if (len(trace) != 6000 or [room for room, _ in groupby(trace, key=lambda r: r[2])]
                != [94, 99, 0, 96, 0] or b'unmapped' in (root/f'wall{run}{town}.log').read_bytes().lower()):
            raise ValueError('Disturbed visit incomplete')
        play = [r for r in trace if r[3] != 0xffffffff]
        if run == 2716:
            if (not play[169][60] & 255 or play[169][62] >> 8 & 255 != 32
                    or any(r[8] & 1 for r in play)
                    or not play[1810][8] & 2 or play[1811][8] & 2):
                raise ValueError('Expected blocked cushion and adjacent pickup')
        elif pos(play[3]) != (1604.162109375, 911.92529296875) or play[3][15]:
            raise ValueError('Expected early displacement before allocation')
        print(run, town, 'Disturbed visit excluded, inventory and journal matched')
        return
    if (run, town) == (2705, 'U'):
        files, inv, _, shelf = expected(root/f'open2269{town}', mode, False)
        check_files(root/f'mount{run}{town}/post', files, inv)
        rows = list(ROW.iter_unpack(path(root, run, town, 'Pa').read_bytes()))
        rooms = [(room, list(group)) for room, group in groupby(rows, key=lambda r: r[2])]
        if len(rows) != 6000 or [room for room, _ in rooms] != [94, 99, 0, 96, 0]:
            raise ValueError('Missing Continue transition')
        for visit, group in enumerate((rooms[2][1], rooms[4][1])):
            seen = 0
            play = [r for r in group if r[3] != 0xffffffff]
            for r in play[:1260]:
                seen |= r[12] | r[13] << 32
            absent = 0x31 | (visit << shelf)
            if (len(play) < 1260 or seen ^ ((1 << 48)-1) != absent or
                    not any(r[60] & 255 and r[62] >> 8 & 255 == 0 for r in play[:1260])):
                raise ValueError('Expected blocked table and two children')
        print('R2705 U blocked table, unswitched files verified separately')
        return
    visits = list(check(root, run, mode, town, routing_trial=True))
    if (run, town) == (2693, 'D'):
        def positions(v):
            raw = path(root, v, town, 'Pa').read_bytes()
            return [pos(r) for r in ROW.iter_unpack(raw) if r[3] < 1260]
        delta = [max(abs(a-b) for a, b in zip(x, y))
                 for x, y in zip(positions(2690), positions(run), strict=True)]
        if ([i for i, d in enumerate(delta) if d] != list(range(1260+1027, 2520))
                or max(delta) != 3.4842529296875):
            raise ValueError('Unexpected D trajectory')
        print('D after Continue diverged at 1027, excluded from matched paths')
    else:
        compare_positions(root, town, run)
    references = {2720: 2719, 2724: 2719, 2728: 2724, 2732: 2728}
    if run in references:
        before = check(root, references[run], mode, town, True, routing_trial=True)
        after = check(root, run, mode, town, True, routing_trial=True)
        for old, new in zip(before, after, strict=True):
            if (new[8] < old[8] or new[-1] > old[-1] or
                    any(a > b for a, b in zip(new[9:15], old[9:15], strict=True))):
                raise ValueError(f'Row coverage regressed {town} {old} -> {new}')
    if run == 2719:
        baseline = list(check(root, 2717, mode, town, routing_trial=True))
        for old, new in zip(baseline, visits, strict=True):
            # Minimum occupancy and missing-model samples at distances 0–3.
            if new[8] < old[8] or any(a > b for a, b in zip(new[9:], old[9:], strict=True)):
                raise ValueError(f'Replacement coverage regressed {town} {old} -> {new}')
    metrics = tuple(value for visit in visits for value in visit[6:8])
    if metrics != CASES[run].get(town, (0, 0, 0, 0)):
        raise ValueError(f'Unexpected model pressure {run} {town} {metrics}')
    trace = ROW.iter_unpack(path(root, run, town, 'Pa').read_bytes())
    play = [r for r in trace if r[3] < 1260]
    if run in (2724, 2728, 2732) and town in 'DZ':
        samples = [r for r in play if r[3] == 984]
        if len(samples) != 2 or any(not r[10] & (1 << 28) for r in samples):
            raise ValueError('Trailing cushion still missing at three tiles')
    if run >= 2694:
        expected_kib = (752 if town == 'D' else 744) if run == 2695 else 748
        primary = {r[60] >> 20 & 1023 for r in play if r[15]}
        # R2712–16 and R2718 sampled the secondary opening in place of structure space.
        structure = run != 2718 and not 2712 <= run <= 2716
        if primary != {expected_kib} or (structure and min(r[14] for r in play if r[15]) < 384*1024):
            raise ValueError('Primary size or structure reserve mismatch')
    floor = [r[63] for r in play if r[3] == 401]
    if floor != [89248, 88992]:
        raise ValueError(f'Unmatched pressure {run} {town} {floor}')
    print(run, town, metrics)


def pressure_turns(root, run, town):
    from check_cluster_walk import check_recovery
    from check_walk_turns import turn_metrics

    mode = 'ABCDUVYZ'.index(town)
    records = check_recovery(root, run, town)
    rows = list(ROW.iter_unpack(path(root, run, town, 'Pa').read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff][:4300]
    if (len(rows) != 6000 or len(play) != 4300 or
            any(r[:2] != (mode, t) for t, r in enumerate(rows)) or
            any(r[2] != 0 or r[3] != t or r[60] >> 31 for t, r in enumerate(play)) or
            any(r[15] != 204*1024 or r[14] < 384*1024 or r[63] < 128*1024
                for r in play[1260:]) or play[401][63] != 89248 or
            b'unmapped' in (root/f'wall{run}{town}.log').read_bytes().lower()):
        raise ValueError(f'Incomplete pressure turn trial {run} {town}')
    phases = list(turn_metrics(run, mode, town, play, records))
    full = sum(play[t][9].bit_count() == 32 for t in range(1440, 3540, 190))
    if (run, town) == (2730, 'A'):
        # The route diverged before the active records changed. The player
        # repeatedly touched the next tile during the reversal interval.
        raw = path(root, 2727, town, 'Pa').read_bytes()
        control = [r for r in ROW.iter_unpack(raw) if r[3] != 0xffffffff][:4300]
        changed = [t for t in range(4300) if pos(play[t]) != pos(control[t])]
        if (changed != list(range(188, 4300)) or
                any(x[6] != y[6] or x[8:14] != y[8:14] for x, y in zip(play[:192], control[:192])) or
                [t for t in range(3540, 4100) if pos(play[t])[0] >= 1472] != list(range(3571, 4100, 28))
                or phases[2][5] != 2):
            raise ValueError('Unexpected disturbed approach')
    elif run == 2722:
        # The unrestricted fifth row made rapid direction changes expensive.
        expected = {'A': (12, 26, 0), 'U': (12, 26, 0),
                    'D': (11, 0, 0), 'Z': (11, 0, 20)}
        if (full, phases[2][5], phases[1][6]) != expected[town]:
            raise ValueError(f'Unexpected rejected turn trial {town}')
    elif (full != 12 or any(p[6] or any(p[7:10]) for p in phases[1:]) or
          phases[2][5] or phases[3][5]):
        raise ValueError(f'Unstable turns {phases}')
    # Check whether gains ahead were paid for by dropping pieces behind.
    from check_cluster_walk import distance
    edges = [0, 0]
    for t in range(1260, 3540):
        row = play[t]
        x, z = (int(k//32) for k in pos(row))
        direction = 1 if (mode + (t-1260)//190) % 2 else -1
        drawn = row[10] | row[11] << 32
        for index, piece in records.items():
            if not drawn & (1 << index) and distance(piece, x, z) == 5:
                edges[int(direction*(piece[1]-x) > 0)] += 1
    phases[1].extend(edges)
    return [pos(r) for r in play], phases


def compare_turns(root, town, trial, reference=2721):
    control, before = pressure_turns(root, reference, town)
    positions, after = pressure_turns(root, trial, town)
    if control != positions:
        raise ValueError(f'Unmatched turn route {town}')
    if trial == 2729:
        if after[1][11] != 263 or after[1][12] != before[1][12] + 48:
            raise ValueError(f'Expected midpoint tradeoff {town}')
        return
    for old, new in zip(before, after, strict=True):
        if new[4] < old[4] or any(a > b for a, b in zip(new[5:], old[5:], strict=True)):
            raise ValueError(f'Turn coverage regression {old} -> {new}')
    if trial >= 2725 and after[1][11] >= before[1][11]:
        raise ValueError(f'No improvement at four tiles {trial} {town}')
    print(trial, town, 'Turn gaps at three, four, five rear and five ahead', before[1][10:], after[1][10:])


if __name__ == '__main__':
    for trial in CASES:
        towns = 'DZ' if trial in (2692, 2693, 2694, 2695, 2703, 2712, 2713, 2718) else 'ADUZ'
        for lab in ('U' if trial == 2711 else towns):
            verify(Path(sys.argv[1]), trial, lab)
    for lab in 'ADUZ':
        pressure_turns(Path(sys.argv[1]), 2722, lab)
        compare_turns(Path(sys.argv[1]), lab, 2723)
        for run in (2725, 2726, 2727):
            compare_turns(Path(sys.argv[1]), lab, run, 2723)
        compare_turns(Path(sys.argv[1]), lab, 2729, 2727)
        if lab == 'A':
            pressure_turns(Path(sys.argv[1]), 2730, lab)
        else:
            compare_turns(Path(sys.argv[1]), lab, 2730, 2727)
        compare_turns(Path(sys.argv[1]), lab, 2731, 2727)
