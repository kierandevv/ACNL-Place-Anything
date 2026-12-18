"""Explain the 14 strict position differences without changing compare_distance."""
import argparse
from pathlib import Path

from compare_distance import DEPTH, LATERAL, outcome, position, trials
from compare_eject import ROW


def compare(house, town, polls, replay):
    forced = {(s, 28) for s in (.25, 14.01, -14.01, 15, -15)}
    rounded = {(s, d) for s in (14, -14) for d in (31.18, 31.25)} if polls == 9 else set()
    failures = set()
    for key, room in house.items():
        outside = town[key]
        if any(a[4:6] != b[4:6] or a[13] != b[13] for a, b in zip(room, outside)):
            raise ValueError(f'{key} animation, yaw or state')
        peak = max(abs(p-q) for a, b in zip(room[1:], outside[1:])
                   for p, q in zip(position(a), position(b)))
        if peak > .001:
            failures.add(key)
        side, depth = key
        if depth == 28:
            contact = town[side, 31]
            if any(a[10:12] != b[10:12] or a[4:6] != b[4:6] or a[13] != b[13]
                   for a, b in zip(outside, contact)):
                raise ValueError(f'{key} differs from the resolved town contact')
        if key not in rounded:
            continue
        if outcome(room) != 'reach':
            raise ValueError(f'{key} expected a reach without activation')
        index = 272 + 180*(DEPTH.index(depth)*len(LATERAL)+LATERAL.index(side))
        for tick in range(11):
            x, y = room[tick], outside[tick]
            r = replay[index+tick]
            if (r[:2] != (x[0], index+tick) or (r[2], r[4]) != x[10:12]
                    or (r[5], r[7]) != y[10:12]):
                raise ValueError(f'{key} replay mismatch at {tick}')
        if any(max(abs(p-q) for p, q in zip(position(x), position(y))) > .001
               for x, y in zip(room[11:], outside[11:])):
            raise ValueError(f'{key} did not converge')
        print(f'{side:+} at {depth} peak {peak:.6f}, both replays matched all 11 positions')
    if failures != forced | rounded:
        raise ValueError(f'Unexpected strict result at {failures ^ (forced | rounded)}')
    print(f'{polls} polls, 160 pairs, {len(forced)} forced differences, {len(rounded)} rounded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D')
    paths = parser.parse_args().profiles
    for i, (item, polls) in enumerate(((0x2b22, 5), (0x2b39, 9))):
        folders = paths[2*i:2*i+2]
        logs = [trials(folder/'Pa445.bin', item, polls, bool(j)) for j, folder in enumerate(reversed(folders))]
        # The indoor probe predicts both coordinate systems from the same input.
        replay = list(ROW.iter_unpack((folders[0]/'Pred1541.bin').read_bytes()))
        if len(replay) != 29180:
            raise ValueError('Incomplete prediction trace')
        compare(*logs, polls, replay)


if __name__ == '__main__':
    main()
