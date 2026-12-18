"""Verify stereo restoration and transitions relative to native completion."""
import argparse
from pathlib import Path

from compare_turn_pickup import read


def cold(rows, active):
    # R1441 saves. Q collected the source, R collected the other player.
    song_slot = 15 if active else 11
    for t in (500, 1400, 2020, 2870):
        row = rows[t]
        shuffle = t > 1770
        playing = active or shuffle
        if row[0] != 0x8ea4a4 or row[8] != 11 or row[6].bit_count() != 31:
            raise ValueError(f'Stereo, library or layout missing at {t}')
        if (row[2], row[5], bool(row[7]), row[13]) != (
                5 if playing else 0, 7 if playing else 0, playing, shuffle):
            raise ValueError(f'Playback at {t}')
        expected = rows[2020][4] if shuffle else (1 if active else 0xffffffff)
        if shuffle and (expected not in (0, 1, 3) or (active and expected == 1)):
            raise ValueError('Shuffle selection')
        if row[4] != expected or row[song_slot] != (expected+1 if playing else 0):
            raise ValueError(f'Wrong saved song at {t}')
    for t in (1080, 2420):
        if rows[t][2] != 999 or rows[t][5] or rows[t][7]:
            raise ValueError(f'Stale actor or playback at {t}')
    for start, end in ((0, 780), (1200, 1600), (2570, 3080)):
        segment = rows[start:end]
        phases = [r[2] for i, r in enumerate(segment) if not i or segment[i-1][2] != r[2]]
        if phases != ([999, 0, 4, 5] if active or start == 2570 else [999, 0]):
            raise ValueError(f'Restore at {start} gave {phases}')
        if phases[-1] == 5:
            audio = next(i for i, r in enumerate(segment) if r[7])
            if segment[audio][5] != 7 or segment[audio][2] != 4 or segment[audio+1][2] != 5:
                raise ValueError(f'Actor response at {start+audio}')


def endings(rows):
    return [t for t in range(901, 6000) if rows[t][10] and not rows[t-1][10]]


def transition(rows, t, first):
    # Native completion, not wall time, is the reference. Song lengths
    # and random choices can differ between two emulator instances.
    change = 3 if first else 2
    old = rows[t-1][13]
    new = rows[t+change][13]
    if old >= 5 or new >= 5 or new == old:
        raise ValueError(f'Invalid change {old} to {new} at {t}')
    for dt in range(-1, change+22):
        r = rows[t+dt]
        phase = 5 if first and dt < 2 else 6 if change <= dt < change+21 else 7
        audio = (7 if dt < 0 or dt >= change+20 else 8 if dt == 0
                 else 1 if dt >= change+4 else 0)
        expected = (phase, audio, int(0 <= dt < change), 1, 257, old if dt < change else new, audio == 7)
        got = (*[r[j] for j in (3, 6, 10, 11, 12, 13)], bool(r[14]))
        if got != expected:
            raise ValueError(f'At {t}+{dt}, got {got}, expected {expected}')


def natural(rows):
    times = endings(rows)
    if not times:
        raise ValueError('Missing natural change')
    for i, t in enumerate(times):
        transition(rows, t, i == 0)
    return len(times)


def stop(house, town, delay):
    ends = [endings(rows) for rows in (house, town)]
    if any(len(times) != 1 for times in ends):
        raise ValueError(f'Expected one completion before Stop, got {ends}')
    a, b = (times[0] for times in ends)
    for rows, t in ((house, a), (town, b)):
        if delay:
            transition(rows, t, True)
        if rows[t+3][3] != 6 or rows[t+3][13] == rows[t][13]:
            raise ValueError('Song did not change')
        if rows[t+delay+10][3] != (7 if delay else 6):
            raise ValueError('Stop did not interrupt the expected phase')
        if any(r[3] or r[11] or r[13] != 0xffffffff for r in rows[t+delay+11:6030]):
            raise ValueError('Playback resumed after Stop')
    early = False
    for dt in range(-1, delay+100):
        h, o = house[a+dt], town[b+dt]
        if any(h[k] != o[k] for k in (3, 4, 8, 10, 11, 12, 15)) or bool(h[14]) != bool(o[14]):
            raise ValueError(f'Stop at {a}, {b} differs at offset {dt}')
        if h[6] != o[6]:
            if (delay, dt, h[6], o[6], h[14], o[14]) != (0, 11, 4, 0, 0, 0):
                raise ValueError(f'Audio state differs at offset {dt}')
            early = True
    return early


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z')
    parser.add_argument('--run', type=int, required=True)
    parser.add_argument('--cold', type=Path, nargs=2, metavar=('Q', 'R'))
    parser.add_argument('--boot', type=int, default=1589)
    args = parser.parse_args()
    count = 0
    early = False
    for col, item in enumerate((0x2a95, 0x2c4a, 0x2c4b, 0x2c4c)):
        pair = args.profiles[2*col:2*col+2]
        logs = [read(d/f'Pa{args.run}.bin', 6400) for d in pair]
        for rows in logs:
            if (rows[750][0] != item or rows[750][3] != 5 or not rows[750][11]
                    or rows[6050][2] != item or rows[-1][2] != 0x29f0 or rows[-1][14]):
                raise ValueError(f'Playback or pickup on {item:04X}')
        if col < 2:
            early |= stop(*logs, col*60)
        else:
            count += sum(natural(rows) for rows in logs)
    print(f'{count} uninterrupted changes, Stop animations and handle timing passed')
    if args.cold:
        for i, profile in enumerate(args.cold):
            cold(read(profile/f'Pa{args.boot}.bin', 3080), bool(i))
        print('Silent and playing stereo restores passed')
    if early:
        raise ValueError('Stop during load clears silent audio state 4 one poll early')


if __name__ == '__main__':
    main()
