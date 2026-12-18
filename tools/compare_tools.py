"""Check furniture priority and native tool controls in private Azahar traces."""
import argparse
from pathlib import Path

from compare_eject import read

TOOLS = (0x3351, 0x3355, 0x3359, 0x334d, 0x335d, 0x3361, 0x3365)
VARIANTS = (0x334c, 0x334e, 0x334f, 0x3358, 0x335a, 0x335b, 0x3359)
CONTROL = TOOLS[:2]+TOOLS[3:]+TOOLS[2:3]
SPAN = 1120


def fixture(rows, item, tool, town, pickup, control=False):
    for t, row in enumerate(rows):
        in_pocket = t < 138 or t >= (456 if pickup else 991)
        equipped = town and 286 <= t < 651
        if (row[0] != item or row[6] != tool or row[8] != int(in_pocket)
                or row[7] != int(t >= 265 and not equipped)):
            raise ValueError(f'{item:04X} with {tool:04X} inventory at {t}')
        if 455 <= t < 460 and row[15] != (2048 if pickup else 1):
            raise ValueError('Missing input')
    if town and bool(rows[454][14] & 1) != (0x334c <= tool <= 0x334f or 0x3358 <= tool <= 0x335b):
        raise ValueError('Unexpected tool arm flag')
    if (not rows[454][9] or rows[-1][9] or (not control and rows[457][4] != (37 if pickup else 159))):
        raise ValueError('Missing actor, hand pose or removal')


def interactions(room, town, item, tool, pickup):
    fixture(room, item, tool, False, pickup)
    fixture(town, item, tool, True, pickup)
    # The D-pad changes facing only in town. Compare after the paired
    # approach, before putting the tool away, then from the second approach.
    for t in range(425, SPAN):
        if 650 <= t < 788:
            continue
        a, b = room[t], town[t]
        if a[4:6] != b[4:6] or a[11:13] != b[11:13] or bool(a[9]) != bool(b[9]):
            raise ValueError(f'{item:04X} with {tool:04X} animation or actor at {t}')
    if not pickup and (room[461][11] == room[455][11] or room[826][11] == room[820][11]):
        raise ValueError('Missed switch')


def controls(before, after, item, tool):
    for rows in (before, after):
        fixture(rows, item, tool, True, False, control=True)
        if rows[456][3] in (6, 196) or rows[455][11] != rows[600][11]:
            raise ValueError('Did not use the tool')
    for t in range(425, 650):
        if before[t][3:9] != after[t][3:9] or before[t][11:] != after[t][11:]:
            raise ValueError(f'{item:04X} free tool action {tool:04X} changed at {t}')


def passive(folders):
    tested = {0x3359: set(), 0x334d: set()}
    for profile in 'AB':
        first = read(folders[profile]/'Pa1320.bin', 7*SPAN)[:SPAN]
        if (first[463][3] != 79 or first[996][3] != 93 or first[-1][8] or not first[-1][9]):
            raise ValueError('Missing pre-fix shovel and foot-fill sequence')
    for profile in 'UVYZ':
        log = read(folders[profile]/'Pa1321.bin', 7*SPAN)
        tool = 0x3359 if profile in 'UV' else 0x334d
        for j in range(7):
            rows = log[j*SPAN:(j+1)*SPAN]
            item = rows[0][0]
            fixture(rows, item, tool, True, False, control=j != 6)
            if j == 6:
                if item != 0x2b22 or rows[462][4] != 619 or rows[826][11] != 1:
                    raise ValueError('Bell control failed')
                continue
            for start, end in ((425, 650), (788, 990)):
                if any(r[3:5] != (6, 12) or r[9] != rows[425][9] or r[11:13] != (1, 2)
                       for r in rows[start:end]):
                    raise ValueError(f'{item:04X} unexpected tool action')
            tested[tool].add(item)
    if len(tested[0x3359]) != 12 or tested[0x3359] != tested[0x334d]:
        raise ValueError('Incomplete tool coverage')
    print('R1321 passed 24 passive trials and four bell controls')


def sounds(rows):
    starts = []
    for t in range(455, 1090):
        for cue in sorted(set(rows[t][8:10]) - {0} - set(rows[t-1][8:10])):
            starts.append((t, cue))
    return starts


def hand_paths(folders, run, pairs, tools):
    import numpy as np
    from compare_pickup_pose import joints

    peaks = {}
    release = 0
    for pair, item in zip(pairs, (0x2c40, 0x2b22)):
        logs = [read(folders[n]/f'Pa{run}.bin', 14*SPAN) for n in pair]
        poses = [read(folders[n]/f'Arms{run}.bin', 14*SPAN) for n in pair]
        for i in range(14):
            start, end = i*SPAN, (i+1)*SPAN
            pickup = i >= 7
            tool = tools[i % 7]
            interactions(*(log[start:end] for log in logs), item, tool, pickup)
            a, b = [pose[start:end] for pose in poses]
            for pose, log in zip((a, b), logs):
                if any(x[:5] != (item, start+t, tool, y[15], y[4])
                       for t, (x, y) in enumerate(zip(pose, log[start:end]))):
                    raise ValueError(f'R{run} {pair} tool samples out of sync')
            if sounds(a) != sounds(b):
                raise ValueError(f'R{run} {pair} tool {tool:04X} cue starts')
            release = max(release, sum(set(x[8:10]) != set(y[8:10])
                                       for x, y in zip(a[455:], b[455:])))
            delta = np.abs(joints(np.array(a, dtype='<u4')) - joints(np.array(b, dtype='<u4')))
            windows = [(464, 482)] if pickup else [(459, 462), (824, 850), (998, 1017)]
            if not pickup and item == 0x2b22:
                windows.append((462, 480))
            for lo, hi in windows:
                error = delta[lo:hi].max()
                if not np.isfinite(error) or (run >= 1451 and error >= .001):
                    raise ValueError(f'R{run} {pair} {tool:04X} hands at {lo}–{hi-1}: {error}')
                peaks[lo] = max(peaks.get(lo, 0), float(error))
    if run in (1445, 1446) and min(peaks[459], peaks[464]) < 5:
        raise ValueError('Missing original arm conflict')
    print(f'R{run} 28 tool pairs, peaks {peaks}, up to {release} different cue samples')


def after_furniture(folders):
    for profile in 'ABCD':
        washer = profile in 'AC'
        pickup = profile in 'CD'
        log = read(folders[profile]/'Pa1453.bin', 7*1320)
        native = read(folders['U' if washer else 'V']/'Pa1162.bin', 7*SPAN)
        for i, tool in enumerate(CONTROL):
            trial = log[i*1320:(i+1)*1320]
            if (trial[457][4] != (37 if pickup else 159) or not trial[454][9]
                    or trial[-1][9] or trial[-1][8] != 1):
                raise ValueError(f'{profile} {tool:04X} missing interaction or pickup')
            for t, row in enumerate(trial):
                if (row[0] != (0x2c40 if washer else 0x2b22) or row[6] != tool
                        or row[7] != int(265 <= t < 286 or t >= 851)):
                    raise ValueError(f'{profile} {tool:04X} pocket at {t}')
                if 625 <= t < 850:
                    ref = native[i*SPAN+t-200]
                    if (row[3:8] != ref[3:8] or row[13:] != ref[13:]
                            or row[8] != pickup or bool(row[9]) == pickup):
                        raise ValueError(f'{profile} {tool:04X} free action at {t}')
    print('R1453 matched 28 native tool actions after furniture use or pickup')


def held_moves(folders, run, profiles, tools):
    import numpy as np
    from compare_pickup_pose import joints

    size = len(tools)*1600
    peaks = np.zeros(4)
    # Use the first north-facing room sequence. Subsequent room camera
    # rotations change the mapping between stick input and world motion.
    for ref, town, item in zip('UV', profiles, (0x2b22, 0x2c40)):
        room, pose = [np.array(read(folders[ref]/f'{base}1456.bin', 3200), dtype='<u4')[:1600]
                      for base in ('Pa', 'Arms')]
        logs = [np.array(read(folders[town]/f'{base}{run}.bin', size), dtype='<u4')
                for base in ('Pa', 'Arms')]
        for j, tool in enumerate(tools):
            trial, arms = [log[j*1600:(j+1)*1600] for log in logs]
            active = slice(457, 1251)
            if (np.any(trial[:, 0] != item) or np.any(trial[:, 6] != tool)
                    or np.any(trial[286:1471, 7]) or trial[-1, 7] != 1
                    or trial[-1, 8] != 1 or trial[-1, 9] or not trial[457, 9]
                    or np.any(trial[active, 14]) or np.any(trial[active, 3] != 196)
                    or np.any(trial[455:1370, [4, 5, 8, 12, 15]] != room[455:1370, [4, 5, 8, 12, 15]])):
                raise ValueError(f'{town} {tool:04X} broken grip, turn or pickup')
            for a, b in ((trial[:, 10:12], room[:, 10:12]), (arms[:, [5, 7]], pose[:, [5, 7]])):
                positions = a[active].copy().view('<f4') - b[active].copy().view('<f4')
                if not np.allclose(positions, (1056, 608), rtol=0, atol=.001):
                    raise ValueError(f'{town} {tool:04X} player or actor moved off course')
            cues = [(t, arms[t, 8]) for t in range(455, 1370)
                    if arms[t, 8] and arms[t, 8] != arms[t-1, 8]]
            if cues != [(487, 0x10007d8), (687, 0x10007d8), (881, 0x10007da),
                        (1081, 0x10007da), (1341, 0x1000951)]:
                raise ValueError(f'{town} {tool:04X} movement or pickup cue')
            delta = np.abs(joints(pose)-joints(arms))
            for k, t in enumerate((482, 682, 882, 1082)):
                if not np.isfinite(delta[t:t+48]).all() or delta[t:t+48].max() >= .1:
                    raise ValueError(f'{town} {tool:04X} unexpected pose at {t}')
                peaks[k] = max(peaks[k], float(delta[t:t+48].max()))
    print(f'R{run} held movement peaks {peaks}')


def loaded_table(folders):
    import numpy as np
    from compare_pickup_pose import joints

    for profile in 'UVYZ':
        for t, row in enumerate(read(folders[profile]/'Pa1463.bin', 1600)):
            tv = 260 <= t < 398 or t >= 1264
            support = t < 138 or t >= 1421
            net = t >= 530 and (profile in 'UV' or not 551 <= t < 1531)
            if (row[2], row[6], row[13]) != (tv, support, net):
                raise ValueError(f'{profile} TV, table or net pocket count at {t}')
    for ref, town in ('AC', 'BD'):
        a, b = [np.array(read(folders[n]/'Pa1462.bin', 1600), dtype='<u4') for n in (ref, town)]
        active = slice(705, 1490)
        # Indoors L still turns the support. Outside L selects the TV.
        moving = 12 if town == 'C' else 8
        if (np.any(a[active, [4, 5, 15]] != b[active, [4, 5, 15]])
                or np.any(a[active, 8] != b[active, moving])
                or a[900, 8] != 49152 or a[1100, 8] or b[1262, 4] != 166 or b[1422, 4] != 37
                or not b[900, 7] or not b[900, 9] or b[1350, 9] or not b[1350, 7] or b[-1, 7]
                or np.any(b[707:1171, 14]) or not b[700, 14]
                or (town == 'C' and np.any(b[active, 8]))
                or (town == 'D' and np.any(a[active, 12] != b[active, 12]))):
            raise ValueError(f'{town} loaded turn or pickup failed')
        x, y = [joints(np.array(read(folders[n]/'Arms1462.bin', 1600), dtype='<u4'))
                for n in (ref, town)]
        for lo, hi, limit in ((732, 780, .1), (952, 1000, .1), (1266, 1292, .001), (1426, 1448, .001)):
            error = np.abs(x[lo:hi]-y[lo:hi]).max()
            if not error < limit:
                raise ValueError(f'{town} loaded pose at {lo}: {error}')
            print(f'R1462 {town} at {lo}: {error:.6f}')


def step_paths(folders, run, profiles, tools):
    import numpy as np
    from compare_pickup_pose import joints

    held_moves(folders, run, profiles[2:], tools)
    peaks = np.zeros((2, 3))
    active = slice(459, 1251)
    for ref, town in zip(profiles[:2], profiles[2:]):
        for name in ('Frames', 'Arms', 'Feet'):
            # Frames contains the native frame controller without a row counter.
            room, outdoor = [np.fromfile(folders[n]/f'{name}{run}.bin', dtype='<u4')
                             .reshape(len(tools), 1600, 16) for n in (ref, town)]
            # Indoor camera can change between trials. Compare to the
            # first uninterrupted north-facing reference for each model.
            baseline = room[0]
            if name == 'Frames':
                frames = baseline[:, 2].copy().view('<f4')
                if (frames[481] or frames[511] != 24 or frames[512]
                        or frames[530] or frames[531] != 1):
                    raise ValueError('Missing room step or idle cycle')
                if np.any(outdoor[:, 456:1251, 2] != baseline[456:1251, 2]):
                    raise ValueError(f'{town} body frame differs from room')
                continue
            for i, trial in enumerate(outdoor):
                delta = np.abs(joints(baseline)[active]-joints(trial)[active])
                index = int(name == 'Feet')
                peaks[index] = np.maximum(peaks[index], delta.max(axis=0))
    print(f'R{run} hand and foot peak differences {peaks.tolist()}')
    if not np.all(peaks < [[.05, .05, .05], [.5, .5, .01]]):
        raise ValueError('Unexpected joint difference during movement')


def resisted_moves(folders, run, profiles, durations, turn=False):
    import numpy as np

    for index, (ref, town) in enumerate(zip(profiles[:2], profiles[2:])):
        left, right = [np.array(read(folders[n]/f'Pa{run}.bin', 6400), dtype='<u4')
                       .reshape(4, 1600, 16) for n in (ref, town)]
        x, y = [np.fromfile(folders[n]/f'Frames{run}.bin', dtype='<f4').reshape(4, 1600, 16)
                for n in (ref, town)]
        for j, (stick, button) in enumerate(durations):
            a, b = left[j], right[j]
            back = 732 + max(7, stick)
            idle = max(back+1, 732+button)
            windup = 160 if index else 162
            if turn:
                if (a[back+1, 4] != (165 if j % 2 else 164)
                        or b[back+25, 12] != (49152 if j % 2 else 16384)
                        or np.any(a[back:idle, 12] != b[back:idle, 12])):
                    raise ValueError(f'{town} failed direct turn {j}')
            end = back+1 if turn else idle
            if (not a[705, 9] or not b[705, 9] or a[-1, 9] or b[-1, 9]
                    or a[-1, 8] != 1 or b[-1, 8] != 1
                    or np.any(a[732:back, 4] != windup) or np.any(a[back:end, 4] != 159)
                    or a[idle, 4] != 12 or np.any(a[705:idle+1, [4, 5, 15]] != b[705:idle+1, [4, 5, 15]])
                    or np.any(x[j, 706:idle, 2] != y[j, 706:idle, 2])
                    or np.any(b[732:end, 10:13] != b[705, 10:13])):
                raise ValueError(f'{town} blocked move {j} with stick {stick} and A {button}')
    print(f'R{run} matched eight blocked moves through release')


def early_release(folders, run, profiles, durations):
    import numpy as np

    for rotating, (ref, town) in enumerate(zip(profiles[:2], profiles[2:])):
        a, b = [np.array(read(folders[n]/f'Pa{run}.bin', 5600), dtype='<u4') for n in (ref, town)]
        x, y = [np.fromfile(folders[n]/f'Frames{run}.bin', dtype='<f4').reshape(5600, 16)
                for n in (ref, town)]
        for i in range(32):
            start = 480+150*i
            cut = durations[i//2]
            clip = (165, 164) if rotating else (162, 160)
            finish = 26 if rotating else 33
            idle = max(finish+1, cut+2)
            check = slice(start-5, start+idle+1)
            if (a[start+2, 4] != clip[i % 2] or a[start+finish, 4] != 159
                    or a[start+idle, 4] != 12 or a[start+cut, 15] or not a[start+cut-1, 15]
                    or np.any(a[check, [4, 5, 12, 15]] != b[check, [4, 5, 12, 15]])
                    or np.any(x[check, 2] != y[check, 2])
                    or np.any(b[check, 9] != b[455, 9]) or not b[455, 9]):
                raise ValueError(f'R{run} {town} release {i} after {cut} updates')
            pos = b[check, 10:12].copy().view('<f4') - a[check, 10:12].copy().view('<f4')
            if not np.allclose(pos, (1056, 704), rtol=0, atol=.001):
                raise ValueError(f'R{run} {town} actor position at {i}')
        if b[-1, 8] != 1 or b[-1, 9] or b[-1, 7] != 1:
            raise ValueError('Missing pickup or tool stow')
    print(f'R{run} matched 64 releases through idle')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace directories')
    args = parser.parse_args()
    folders = dict(zip('ABCDUVYZ', args.profiles))
    passive(folders)
    after_furniture(folders)
    loaded_table(folders)
    early_release(folders, 1490, 'ABCD', (1, 2, 3, 4, 5, 6, 7, 8, 12, 18, 22, 23, 24, 25, 30, 31))
    early_release(folders, 1491, 'UVYZ', (9, 10, 11, 13, 14, 15, 16, 17, 19, 20, 21, 26, 27, 28, 29, 32))
    resisted_moves(folders, 1484, "ABCD", ((14, 14), (8, 8), (7, 520), (32, 520)))
    resisted_moves(folders, 1485, "UVYZ", ((25, 520), (9, 520), (4, 9), (5, 5)))
    resisted_moves(folders, 1487, "UVYZ", [(t, 520) for t in (25, 9, 7, 32)], turn=True)
    step_paths(folders, 1486, "ABCD", TOOLS[:3])
    step_paths(folders, 1492, "ABCD", TOOLS[:3])
    step_paths(folders, 1473, "ABCD", TOOLS)
    step_paths(folders, 1474, "UVYZ", VARIANTS)
    held_moves(folders, 1460, "CD", TOOLS)
    held_moves(folders, 1461, "YZ", VARIANTS)
    for run in (1445, 1451):
        hand_paths(folders, run, ('AC', 'BD'), TOOLS)
        hand_paths(folders, run+1, ('UY', 'VZ'), VARIANTS)
    for run, pairs, tools, count in ((1161, ('AC', 'BD'), TOOLS, 14),
                                     (1163, ('AC', 'BD'), TOOLS, 14),
                                     (1164, ('UY', 'VZ'), VARIANTS, 14),
                                     (1162, ('UY', 'VZ'), CONTROL, 7)):
        for item, pair in zip((0x2c40, 0x2b22), pairs):
            logs = [read(folders[n]/f'Pa{run}.bin', count*SPAN) for n in pair]
            for j in range(count):
                a, b = (log[j*SPAN:(j+1)*SPAN] for log in logs)
                if run == 1162:
                    controls(a, b, item, tools[j])
                else:
                    interactions(a, b, item, tools[j%7], j >= 7)
        print(f'R{run} passed {2*count} pairs')


if __name__ == '__main__':
    main()
