"""Verify the tight-stage model pool and replay the R1974 control failure."""
import argparse
import struct
from pathlib import Path

from compare_extra_pool import RESERVE, check, check_building_run
from compare_mount_recovery import EMPTY, read, snapshot

COMPACT = 376 * 1024


def swaps(root, profile, run):
    folder = root/f'azdense{profile}/user/sdmc/Vapecord'
    source = '2' if run == 1982 else profile
    original = snapshot(root/f'mount1917{source}/pre')
    _, _, pieces, links = original
    lamps = {pieces[n][1:3]: pieces[n][0] for n in links}
    order = list(reversed(range(16)))
    if run >= 1976:
        order += [(i*7+5) % 16 for i in range(16)] + list(range(16))
    rows = read(folder/f'Pa{run}.bin', 24500 if run == 1983 else len(order)*500)
    minimum = min(r[9] for r in rows if r[14])
    if minimum < RESERVE:
        raise ValueError('Stage reserve lost')
    passed = 0
    for i, index in enumerate(order):
        start = 500*i
        cell = (40, 43, 39, 44)[index % 4], 25+2*(index//4)
        expected = lamps[cell]
        taken, end = rows[start+210], rows[start+499]
        if taken[0] != expected or end[0] != expected:
            raise ValueError('Wrong approach order')
        if run == 1974 and profile == '3' and i >= 13:
            # Wrong adjacent pickup. The attempted destination still had a lamp.
            if taken[2] != 0x2a0a or end[2] != 0x2a0a or end[11] != 60:
                raise ValueError('Missing displaced control')
            continue
        if run >= 1976:
            for t in (start+90, start+235):
                pos = rows[t][15]
                if ((pos >> 16)//32, (pos & 65535)//32) != (cell[0], cell[1]+1):
                    raise ValueError(f'Wrong approach tile at {t}')
        if run >= 1979:
            kib = {1979: 176, 1982: 192+16*int(profile), 1983: 192}[run]
            if end[12] != kib*1001:
                raise ValueError(f'Unexpected graphics sizing at {i}')
        # After a refused Display, subsequent gestures do not constitute
        # independent retries. Verify the retained item until the end.
        failures = {(1976, '2'): 20, (1976, '3'): 20, (1979, '2'): 23, (1979, '3'): 23}
        if i == failures.get((run, profile)):
            if taken[2] != expected or any(r[2] != expected or r[11] != 54 or r[4] != 31
                                          for r in rows[start+499::500]):
                raise ValueError('Missing graphics refusal')
            if run == 1979 and min(end[8], end[10]) >= 22420:
                raise ValueError('Unexpected graphics space on refusal')
            break
        if run >= 1979 and min(end[8], end[10]) < 22420:
            raise ValueError(f'Unexpected graphics admission at {i}')
        if taken[2] != expected or taken[3:7] != (31, 31, 16, 15):
            raise ValueError(f'Wrong pickup in {run}/{profile} at {i}')
        if end[2:7] != (EMPTY, 32, 32, 16, 16) or end[7] < 96000 or end[11] != 10:
            raise ValueError(f'Wrong replacement in {run}/{profile} at {i}')
        passed += 1
    expected_save = original
    if run == 1983:
        if rows[-1][0] != 24260:
            raise ValueError('Missing Save and Quit')
        check_building_run(root, profile, run, root/f'mount1917{source}/pre',
                           root/f'mount{run}{profile}/post', 2)
        expected_save = original[0], original[1]+1, pieces, links
    if snapshot(root/f'mount{run}{profile}/post') != expected_save:
        raise ValueError(f'Unexpected inventory or layout in {run}/{profile}')
    return passed, minimum, min(min(r[13:15]) for r in rows[499:len(order)*500:500])


def compare(root):
    for run in (1974, 1975, 1976, 1979, 1982, 1983):
        results = [swaps(root, i, run) for i in '0123']
        print(run, 'replacements, minimum stage and model openings', results)
    for i in '0123BC':
        start = root/f'extra{i}' if i in 'BC' else root/f'mount1983{i}/post'
        initial = snapshot(start)
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        trials = (1977, 1978, 1980, 1981, 1984, 1985) if i in 'BC' else (1984, 1985)
        for run in trials:
            doors = run in (1977, 1980, 1984)
            post = root/f'mount{run}{i}/post'
            rows = read(folder/f'Pa{run}.bin', 1580 if doors else 1600)
            # Preserve the incomplete opening as a regression fixture.
            # All subsequent house and distance returns must be complete.
            short = run == 1984 and i == '2'
            if short:
                if any(r[4:7] != (30, 15, 15) for r in rows[64:340]):
                    raise ValueError('Unexpected change to the short opening')
                print('KNOWN MISS: R1984 profile 2 started with 15 pairs')
            opening = check(rows, 1966 if doors else 1967, COMPACT,
                            initial_pairs=15 if short else 16)
            check_building_run(root, i, run, start, post, 2 if doors else 3)
            if snapshot(post) != initial:
                raise ValueError(f'Save or layout changed in {run}/{i}')
            print(run, i, opening)
            if short:
                # The same diagnostic appended the retry to the original.
                both = list(struct.iter_unpack('<16I', (folder/'Pa1986.bin').read_bytes()))
                if len(both) != 3160 or both[:1580] != list(rows):
                    raise ValueError('Wrong retry trace')
                retry = root/'mount19862/post'
                check_building_run(root, i, 1986, start, retry, 2)
                if snapshot(retry) != initial:
                    raise ValueError('Retry changed the layout')
                print(1986, i, check(both[1580:], 1966, COMPACT))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    compare(parser.parse_args().root)
