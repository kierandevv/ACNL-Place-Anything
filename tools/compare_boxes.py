"""Validate native music box playback and tap timing in isolated EUR WA trials."""
import argparse
from pathlib import Path

from box_saves import FIRST, saves, stack_saves
from compare_eject import read

COUNT = 91
PHASES = ((630, 1), (646, 2), (677, 3), (886, 4), (917, 5), (1126, 6),
          (1157, 7), (1366, 4), (1397, 5))


def playback(rows, item):
    if (rows[330][2] != item or rows[1640][2] != 0x7ffe or rows[1641][2] != item
            or rows[-1][2] != item or rows[-1][14] != 6):
        raise ValueError('Music box Display or pickup failed')
    handle = rows[677][5]
    if not handle:
        raise ValueError('Missing music box voice')
    for t in range(630, 1640):
        r = rows[t]
        phase = next(p for start, p in reversed(PHASES) if start <= t)
        playing = 0 if t < 677 else 2 if phase in (3, 7) else 3
        frame = max(0, min(209, t-677)) + max(0, min(209, t-1157))
        if (r[0] != item or r[2] != 0x7ffe or r[13] != 2 or r[8] != phase
                or r[4] != playing or r[10] != frame or r[5] != (handle if playing else 0)
                or r[9] != (item-FIRST if playing else 0xffffffff)):
            raise ValueError(f'Wrong song, lid phase or playback position at {t}')


def paired(room, town, item):
    for rows in (room, town):
        playback(rows, item)
    for t in range(630, 1800):
        a, b = room[t], town[t]
        if (a[:5] != b[:5] or a[6:14] != b[6:14] or a[15] != b[15]
                or (196 if a[14] in (98, 67) else a[14]) != b[14]):
            raise ValueError(f'Player or actor mismatch at {t}')


def audio(folder, run, house, town, other):
    from compare_pcm import RATE, align, correlation, read as pcm
    import numpy as np

    def recording(key):
        return pcm(folder / f'a{run}{key}.pcm')

    room = recording(house)
    for tick in (695, 1175):
        i = round((91.8 + tick*.03343)*RATE)
        j = round((62 + tick*.03343)*RATE)
        ref = room[i:i+4*RATE]
        results = []
        for key in (town, other):
            clip = recording(key)[j:j+6*RATE]
            if len(clip) != 6*RATE or len(ref) != 4*RATE:
                raise ValueError('Incomplete recording')
            lag = align(ref[:RATE], clip[:3*RATE])
            results.append(correlation(ref[RATE:], clip[lag+RATE:lag+4*RATE]))
        score, control = results
        print(f'{house}/{town} {tick} L/R {score.round(3)}, other song {control.round(3)}')
        if np.any(score < .25) or np.any(score-control < .20):
            raise ValueError('Unconfirmed song identity')


def cluster(rows):
    seen = set()
    for r in rows:
        active, t, audio_count, faded, ready, other, drawn, shared = r[:8]
        if faded or other or shared or active != r[10].bit_count() or active > 12:
            raise ValueError(f'Invalid actor binding at {t}')
        if 350 <= t < 1800 or t >= 2500:
            if (active, audio_count, ready, drawn) != (12, 12, 12, 12):
                raise ValueError(f'Incomplete cluster at {t}')
        elif 2000 <= t < 2140 and active:
            raise ValueError('Cluster did not stream out')
        if not 360 <= t < 1800:
            continue
        dt = (t-360) % 120
        song = r[8]-FIRST
        if not 0 <= song < COUNT:
            raise ValueError(f'Unexpected box at {t}')
        if dt == 0:
            seen.add(song)
        phase = 2 if dt < 31 else 3 if dt < 70 else 4 if dt < 101 else 5
        if (r[9] != phase or r[12] != (0 if dt < 31 else 2 if dt < 70 else 3)
                or r[13] != (0xffffffff if dt < 31 else song)
                or bool(r[14]) != (dt >= 31) or r[15] != min(39, max(0, dt-31))):
            raise ValueError(f'Wrong box voice, phase or song at {t}')
    if len(seen) != 12:
        raise ValueError('Missing unique box')
    return seen


def restart(rows, item):
    if rows[4041][2] != item or rows[-1][2] != item:
        raise ValueError('Failed pickup after replay')
    for t in range(630, 4040):
        row = rows[t]
        phase = (1 if t < 646 else 2 if t < 677 else 3 if t < 3438 else
                 0 if t < 3469 else 1 if t < 3686 else 2 if t < 3717 else 3)
        playing = phase == 3
        frame = t - (677 if t < 3438 else 3717) if playing else 0
        if (row[0] != item or row[2] != 0x7ffe or row[8] != phase
                or row[4] != 2*playing or bool(row[5]) != playing or row[10] != frame
                or row[9] != (item-FIRST if playing else 0xffffffff)):
            raise ValueError(f'Wrong wind-down or restart at {t}')


def stage(rows):
    for i, r in enumerate(rows):
        if (r[:7] != (32, i, 32, 0, COUNT, 11, 102) or not r[7]
                or r[8] != i or r[10] != 0xffffffff):
            raise ValueError(f'Incomplete reload on town entry {i+1}')


def tabletop(room, town, item):
    for rows in (room, town):
        if (rows[330][2] != 0x29e4 or rows[483][2] != 0x7ffe or rows[690][2] != item
                or rows[843][2] != 0x7ffe or rows[2003][2] != 0x7ffe or rows[2004][2] != item
                or rows[2002][12] != 166):
            raise ValueError('Unexpected tabletop transfer')
        for t in range(990, 2000):
            r = rows[t]
            phase = next(p for start, p in reversed(PHASES) if start <= t-360)
            frame = max(0, min(209, t-1037)) + max(0, min(209, t-1517))
            if (r[8] != phase or r[11] >= 48 or r[10] != frame
                    or bool(r[5]) != (t >= 1037) or r[9] != (item-FIRST if t >= 1037 else 0xffffffff)):
                raise ValueError(f'Wrong tabletop song or parent at {t}')
    for t in range(990, 2040):
        a, b = room[t], town[t]
        if (a[:5] != b[:5] or a[6:11] != b[6:11] or a[12:14] != b[12:14]
                or (196 if a[14] in (98, 67) else a[14]) != b[14]):
            raise ValueError(f'Unmatched tabletop actor or player at {t}')


def projection(room, town, item):
    from compare_world_audio import value

    for t in range(843, 1320):
        a, b = room[t], town[t]
        if (a[0] != item or b[0] != item or a[2] != 0x7ffe or b[2] != 0x7ffe
                or a[11] >= 48 or b[11] >= 38 or a[13] != b[13] or a[7] != b[7]):
            raise ValueError(f'Unexpected projection fixture at {t}')
        for row in (a, b):
            if value(row[10])-value(row[12]) != 24:
                raise ValueError('Wrong surface height')
        for j in (4, 5, 9, 15):
            tolerance = .001 if j in (4, 5) else .00001
            if abs(value(a[j])-value(b[j])) > tolerance:
                raise ValueError(f'{item:04X} audio field {j} at {t}')
    for rows in (room, town):
        if rows[870][6] != 0x1000950 or abs(value(rows[870][15])-.972) > .00001:
            raise ValueError('Missing placement cue or incorrect gain')


def handoff(room, town, first, second, pause):
    for t in range(980, 2070):
        a, b = room[t], town[t]
        for r in (a, b):
            if r[0] != first or r[2] != 0x7ffe or (r[8] and r[13]):
                raise ValueError(f'Unexpected music box ownership at {t}')
        for j in (3, 4, 6, 7, 9, 10, 11, 12, 14, 15):
            if a[j] != b[j]:
                raise ValueError(f'Handoff field {j} differs at {t}')
        for j in (8, 13):
            if bool(a[j]) != bool(b[j]):
                raise ValueError(f'Voice lifetime differs at {t}')
    for t, slot, item in ((1077, 6, first), (1317, 11, second),
                          (1557, 6, first), (1797, 11, second)):
        r = town[t]
        if (r[slot] != 3 or r[slot+1] != 2 or not r[slot+2]
                or r[slot+3] != item-FIRST or r[slot+4] != 0):
            raise ValueError(f'Missing fresh song at {t}')
    if town[1250][6] != (5 if pause else 3):
        raise ValueError('Wrong state before handoff')
    if any(r[2071][2] != second for r in (room, town)):
        raise ValueError('Missing pickup after handoff')


def interruptions(room, town, pickup):
    for rows in (room, town):
        if pickup:
            if (rows[660][8] != 2 or rows[661][2] != FIRST+90
                    or any(r[4] or r[5] or r[2] != FIRST+90 for r in rows[661:])):
                raise ValueError('Pickup during startup left a song or lost the box')
        else:
            if (rows[1641][2] != FIRST or rows[686][10] != 9 or rows[757][10] != 9
                    or not rows[677][5] or rows[1157][5] != rows[677][5]):
                raise ValueError('Rapid taps lost the original song')
        if rows[646][8] != 2:
            raise ValueError('Missing opening lid')
    for t in range(630, 1800):
        a, b = room[t], town[t]
        if (a[:5] != b[:5] or bool(a[5]) != bool(b[5]) or a[7:11] != b[7:11]
                or a[12:14] != b[12:14] or a[15] != b[15]):
            raise ValueError(f'Interruption mismatch at {t}')
    for j in (6, 11):
        def cues(rows):
            return [(t, rows[t][j]) for t in range(630, 1800)
                    if rows[t][j] and rows[t][j] != rows[t-1][j]]
        if cues(room) != cues(town):
            raise ValueError('Interruption sound onset mismatch')


def resumed(rows, item):
    if rows[4041][2] != item or rows[-1][2] != item:
        raise ValueError('Failed pickup after resumed playback')
    for t in range(630, 4040):
        phase = (1 if t < 646 else 2 if t < 677 else 3 if t < 886 else
                 4 if t < 917 else 5 if t < 1126 else 6 if t < 1157 else
                 7 if t < 3709 else 0 if t < 3740 else 1 if t < 3826 else
                 2 if t < 3857 else 3)
        active = phase in (3, 4, 5, 6, 7)
        state = 3 if phase in (4, 5, 6) else 2 if active else 0
        frame = (t-3857 if t >= 3857 else t-1157+209 if phase == 7 else
                 209 if state == 3 else t-677 if active else 0)
        r = rows[t]
        if (r[0] != item or r[2] != 0x7ffe or r[4] != state or bool(r[5]) != active
                or r[8] != phase or r[9] != (item-FIRST if active else 0xffffffff)
                or r[10] != frame):
            raise ValueError(f'Wrong resumed song, lid or clock at {t}')


def revisit(room, town, item, door):
    paused = item == FIRST
    for rows, visit in ((room, True), (town, door)):
        if (rows[1069][8] != (5 if paused else 3) or not rows[1069][5]
                or rows[1069][10] != (209 if paused else 392)
                or rows[1069][3] or rows[1550][3] != int(visit)
                or rows[2161][2] != item or rows[-1][2] != item):
            raise ValueError('Missing music box departure, return or pickup')
        for t in range(1550, 2160):
            r = rows[t]
            phase = 1 if t < 1806 else 2 if t < 1837 else 3
            active = phase == 3
            if (r[0] != item or r[2] != 0x7ffe or r[4] != 2*active or bool(r[5]) != active
                    or r[8] != phase or r[9] != (item-FIRST if active else 0xffffffff)
                    or r[10] != max(0, t-1837)):
                raise ValueError(f'Wrong song or resume point after return at {t}')
    if not door and (town[1079][8] != 999 or town[1450][8] != 999):
        raise ValueError('Box remained in range')


def capacity(rows):
    mode = rows[0][11]
    expected = 26 if mode == 4 else 12
    boxes = 4 if mode == 4 else 12
    for t, r in enumerate(rows):
        if r[11] != mode or r[0] != r[10].bit_count() or r[7]:
            raise ValueError('Incorrect capacity profile or actor ownership')
        if 350 <= t < 720 or t >= 1400:
            if (r[0] != expected or r[4] != expected or r[8] != boxes or r[9] != 1
                    or r[12] != (92872 if mode == 4 else 76488)):
                raise ValueError(f'Unexpected model pressure at {t}')
    if rows[990][0] or rows[1023][12] != 760520:
        raise ValueError('Model pool did not recover after leaving range')
    return mode


def coexist(room, town, item, probe):
    from compare_world_audio import value

    for t in range(980, 2900):
        a, b = room[t], town[t]
        for j in (0, 2, 3, 6, 7, 9, 10, 11, 12):
            if a[j] != b[j]:
                raise ValueError(f'Stereo or box field {j} differs at {t}')
        if (a[0] != item or bool(a[8]) != bool(b[8]) or bool(a[13]) != bool(b[13])
                or (not probe and a[4] != b[4])):
            raise ValueError(f'Unexpected voice or clip at {t}')
    for rows in (room, town):
        both = rows[2000 if item == FIRST else 1800]
        if (both[7] != 2 or both[12] != 7 or not both[8] or not both[13]
                or both[9] != item-FIRST or both[11] != 0
                or rows[2219][11:13] != (1, 7) or rows[2701][2] != item):
            raise ValueError('Missing simultaneous music, track change or pickup')
    if probe:
        for start in (1524 if item == FIRST else 1284, 2314):
            for t in range(start, start+10):
                for r in (room[t], town[t]):
                    if r[5] != 0x1000867 or value(r[4]) != max(0, t-start-1)/8:
                        raise ValueError(f'Record gain at {t}')
        end = [next(t for t in range(2196, 2221) if not r[t][5]) for r in (room, town)]
        print(f'{item:04X} record loop release in room and town {end}')


def walk_pair(room, town):
    from compare_world_audio import value

    positions = []
    for t in range(1740, 1980):
        a, b = room[t], town[t]
        positions.append(value(a[3])-240)
        for row in (a, b):
            if (row[5] != 0x1000867 or row[12] != 7 or not row[13]
                    or abs(value(row[6])-value(row[7])-64) > .001):
                raise ValueError(f'Missing or displaced stereo during walk at {t}')
        if abs(positions[-1]-(value(b[3])-1296)) > .02:
            raise ValueError(f'Unexpected walk at {t}')
        for j in (4, 6, 7, 8, 9, 10, 14, 15):
            if abs(value(a[j])-value(b[j])) > (.02 if j in (6, 7) else .0001):
                raise ValueError(f'Stereo walk field {j} differs at {t}')
    if min(positions) > -35 or max(positions) < 35:
        raise ValueError('Missing walking directions')


def approaches(room, town, item, walking):
    from compare_world_audio import value

    for rows in (room, town):
        if rows[2621][2] != item or rows[-1][2] != item:
            raise ValueError('Missing pickup after approach trials')
        for i, lid in enumerate((3, 5, 7, 5, 5, 5, 5, 5)):
            t = 640+240*i
            if rows[t][7] != 1 or rows[t+37][8] != lid:
                raise ValueError(f'Unexpected lid response at {t}')
    for t in range(630, 2620):
        a, b = room[t], town[t]
        if (a[0] != item or a[:3] != b[:3] or a[4] != b[4] or bool(a[5]) != bool(b[5])
                or a[6:11] != b[6:11] or a[12:14] != b[12:14]):
            raise ValueError(f'Approach interaction mismatch at {t}')
        for j, origin in ((3, 1056), (11, 640)):
            delta = abs(value(a[j])-value(b[j])+origin)
            if walking or t < 1540 or t >= 2510:
                if delta > .012:
                    raise ValueError(f'Unexpected approach position at {t}')
        if (t-640) % 240 < 100 and abs(value(a[15])-value(b[15])) > .0001:
            raise ValueError(f'Unexpected interaction gain at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--audio', type=Path, help='Private a968A.pcm through a968D.pcm folder')
    parser.add_argument('--cold', nargs=3, type=Path, metavar=('ROOT', 'U', 'V'),
                        help='Snapshot root followed by two isolated trace folders')
    parser.add_argument('--table', action='store_true', help='Check the tabletop trials')
    parser.add_argument('--handoff', action='store_true', help='Check two boxes, interruption and replay')
    args = parser.parse_args()
    folders = dict(zip('ABCD', args.profiles))
    if args.handoff:
        modes = {capacity(read(folder/'Pa1019.bin', 1540)) for folder in args.profiles}
        if modes != {1, 2, 3, 4}:
            raise ValueError('Missing capacity trial')
        for room, town in (('A', 'C'), ('B', 'D')):
            def pair(run, size):
                return [read(folders[k]/f'Pa{run}.bin', size) for k in (room, town)]

            for offset, low in enumerate((0, 3)):
                songs = (FIRST+low, FIRST+90-low)
                first, second = songs[::-1] if room == 'A' else songs
                handoff(*pair(1013+offset, 2500), first, second, bool(offset))
            for run in (1022, 1023):
                approaches(*pair(run, 2840), FIRST+(90 if room == 'A' else 0), run == 1023)
            walk_pair(*pair(1021, 2900))
            for run in (1018, 1020):
                coexist(*pair(run, 2900), FIRST+(90 if room == 'A' else 0), run == 1020)
            for run in (1016, 1017):
                revisit(*pair(run, 2400), FIRST+(90 if room == 'A' else 0), run == 1017)
            interruptions(*pair(1010, 1800), room == 'A')
            for rows in pair(1011, 4200):
                resumed(rows, FIRST+(87 if room == 'A' else 3))
        print('Handoffs, room returns, interrupted playback and completion after resume verified')
    if args.cold:
        saves(*args.cold)
        root, u, v = args.cold
        stack_saves(root/'U', u, FIRST, 985, 2, 2)
        stack_saves(root/'V', v, FIRST+90, 995, 1, 5)
        print('Both table and box reservations verified through reload and pickup')
    if args.table:
        for house, town, item, first, second in (('A', 'C', 0x223e, 0x2ba3, 0x2c2a),
                                                  ('B', 'D', FIRST, FIRST, 0x2f28)):
            tabletop(*(read(folders[k]/'Pa976.bin', 2500) for k in (house, town)), item)
            for run, model in ((983, first), (984, second), (1000, first), (1001, second)):
                projection(*(read(folders[k]/f'Pa{run}.bin', 1320) for k in (house, town)), model)
        print('Two tabletop playbacks and eight tabletop placement sound comparisons passed')
    seen = set()
    for directory in args.profiles:
        for run in (972, 973):
            seen.update(cluster(read(directory / f'Pa{run}.bin', 2740)))
        stage(read(directory / 'Pa974.bin', 7))
    if len(seen) != COUNT:
        raise ValueError('Incomplete song coverage')
    for house, town, other, song, long_song in (('A', 'C', 'D', 90, 87), ('B', 'D', 'C', 0, 3)):
        paired(*(read(folders[key] / 'Pa968.bin', 1800) for key in (house, town)), FIRST+song)
        if args.audio:
            audio(args.audio, 968, house, town, other)
        for key in (house, town):
            restart(read(folders[key] / 'Pa975.bin', 4200), FIRST+long_song)
    print('91 song starts, 28 stage entries and two paired pause and restart tests passed')


if __name__ == '__main__':
    main()
