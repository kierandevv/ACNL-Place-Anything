"""Replay the three historical stereo interruptions with controlled NPC positions."""
import argparse
from pathlib import Path

from compare_fades import check_reaches, read


def replay(original, clear, nearby, tick, house, walking):
    # Compare from the first A press up to the contested one. Shuffle
    # choices and native object pointers differ between processes.
    for i in range(280, tick+1):
        for rows in (clear, nearby):
            a, b = original[i], rows[i]
            # The chosen song is published one poll before Shuffle is flagged.
            shuffled = a[13] or original[i+1][13]
            if (any(a[k] != b[k] for k in (0, 2, 5, 13, 14)) or bool(a[7]) != bool(b[7])
                    or (shuffled and (a[4] >= 91 or b[4] >= 91))
                    or (not shuffled and a[4] != b[4])):
                raise ValueError(f'Different approach or playback at {i}')
    for rows in (clear, nearby):
        r = rows[tick]
        if r[3] != 0x00800000 or r[11] != 1 or r[12] or r[14] != 6:
            raise ValueError(f'Wrong target or input at {tick}')
    if clear[tick][9] < 80**2 or nearby[tick][9] != 16**2+31**2:
        raise ValueError(f'Bad proximity control at {tick}')
    if clear[tick+1][8] & 6 != 6 or clear[tick+85][12] != 3:
        raise ValueError(f'No selector after clear press at {tick}')
    # R1602 D showed a departing villager. Require a full indoor match
    # here, including the second opening. A nearby NPC alone proves nothing.
    if walking:
        check_reaches(house, nearby)
        if nearby[tick+85][12] != 3:
            raise ValueError('The second selector did not open')
        return None
    for rows in (original, nearby):
        r = rows[tick]
        if any(x[14] != 15 or x[4:8] != r[4:8] or x[13] != r[13]
               for x in rows[tick+1:tick+101]):
            raise ValueError(f'Interrupted trial changed playback or action after {tick}')
        idle = next((x[1] for x in rows[tick+1:] if x[14] == 6), None)
        if idle is None:
            raise ValueError('No return to idle')
        if rows is nearby and any(x[8] & 2 or x[12] for x in rows[tick+1:idle]):
            raise ValueError('Furniture handled a conversation')
    return idle-tick-1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=6, help='A B C D U V')
    parser.add_argument('--run', type=int, default=1602)
    args = parser.parse_args()
    for i, (old, tick) in enumerate(((3, 3185), (0, 3435), (2, 2735))):
        folder = args.profiles[old]
        house = read(folder/f'Pa{826+i}.bin', 4140)
        original = read(folder/f'Pa{846+i}.bin', 4140)
        clear, nearby = (read(d/f'Pa{args.run}.bin', 4140) for d in args.profiles[2*i:2*i+2])
        count = check_reaches(house, clear)
        duration = replay(original, clear, nearby, tick, house, args.run == 1602 and i == 1)
        outcome = 'selector opened' if duration is None else f'{duration} standing updates'
        print(f'R{846+i} input at {tick}, {outcome}, {count} clear reaches')


if __name__ == '__main__':
    main()
