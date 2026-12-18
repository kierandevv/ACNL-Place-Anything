"""Check paired tabletop interactions and native saves on private EUR WA fixtures."""
import argparse
from pathlib import Path
import struct

import numpy as np

from check_layout import fingerprint, supports
from compare_eject import read
from compare_pcm import RATE, read as pcm
from compare_receiver_audio import match
from service_saves import snapshot


PAIRS = {
    'U': ((0x2bf4, 0x2d56), ((2, 0), (1, 2), (2, 1))),
    'V': ((0x2d00, 0x2d9c), ((1, 2), (2, 1), (1, 2))),
    'Y': ((0x2b69, 0x2c1b), ((0, 1), (1, 2), (2, 1))),
    'Z': ((0x2b22, 0x2b7b), ((0, 0), (0, 0), (0, 0))),
}


def saves(folder, name):
    ids, states = PAIRS[name]
    base = folder/'before'
    data = (base/'garden_plus.dat').read_bytes()
    key = fingerprint(data[0x5646:0x5646+44])
    previous, initial, original, journal = snapshot(base, key, 15, 32)
    prior = original
    for j, idx in enumerate((3, 8)):
        place = 12+idx*10
        if struct.unpack_from('<I6B', original, place) != (
                ids[j], 168+j, 30, states[0][j]*4, 12, (163, 179)[j], 3):
            raise ValueError('Incorrect initial tabletop pair')
    for i, run in enumerate((1087, 1088, 1089)):
        d = folder/str(run)
        publish = name != 'Z' and i < 2
        gen = 15 if name == 'Z' else min(16+i, 17)
        garden, inventory, raw, pending = snapshot(d, key, gen, 32)
        expected = bytearray(original)
        for j, idx in enumerate((3, 8)):
            place = 12+idx*10
            struct.pack_into('<I6B', expected, place, ids[j], 168+j, 30,
                             states[min(i+1, 2)][j]*4, 12, (163, 179)[j], 3)
        if (raw[12:-4] != expected[12:-4] or initial != inventory
                or supports(raw) != {163: 178, 179: 178}):
            raise ValueError(f'Incorrect saved pair or inventory in {d}')
        if i < 2 and garden == previous:
            raise ValueError(f'Missing game save in {d}')
        if publish:
            if (pending[1816:1824] != garden[160:164]+garden[0x6c28:0x6c2c]
                    or (d/f'Outdoor-{key:08X}-{prior[8] & 1}.bin').read_bytes() != prior):
                raise ValueError(f'Missing fallback or stamp in {d}')
        elif journal != pending:
            raise ValueError(f'Unnecessary layout change in {d}')
        previous, prior, journal = garden, raw, pending


def interactions(name, room, rows, step):
    ids, states = PAIRS[name]
    for t in range(200, 1380):
        expected = tuple(states[1 if step != 1 else 2][j] if t >= 536+430*j
                         else states[step][j] for j in range(2))
        if rows[t][0] != 0xffffffff or rows[t][2] != 0x7ffe or rows[t][9:11] != expected:
            raise ValueError(f'{name} actor, pocket or state mismatch at {t}')
    def cues(row, j):
        # Display can leave a loop on the second handle.
        return sorted((row[7+j], row[11+j]))

    tails = []
    for j in range(2):
        start = 530+430*j
        ref = (1640, 2070)[j] if step == 1 else (809, 1240)[j]
        for k in range(-20, 320):
            a, b = room[ref+k], rows[start+k]
            if (a[4] != b[4] or a[5+j] != b[5+j] or a[15] != b[15]
                    or a[15] != int(0 <= k < 5)):
                raise ValueError(f'{ids[j]:04X} input, pose or clip differs at {k}')
            if cues(a, j) != cues(b, j):
                if (ids[j], step, k, cues(a, j), cues(b, j)) != (0x2d9c, 1, 20, [0, 0x10008e3], [0, 0]):
                    raise ValueError(f'{ids[j]:04X} cue mismatch at {k}')
                tails.append((hex(ids[j]), k))
    if step < 2:
        if rows[1420][15] != 8 or rows[1422][3] != 15 or rows[-1][13] != 1420:
            raise ValueError('Missing save command')
    else:
        for t in range(1380, len(rows)):
            if (rows[t][2] != (0x7ffe if t < 1384 else ids[1])
                    or rows[t][4] != (166 if 1382 <= t < 1412 else 12)
                    or rows[t][0].bit_count() != 31+(t < 1384) or rows[t][13]):
                raise ValueError(f'Bad pickup at {t}')
    return tails


def beats(room, town, rows, run):
    cues = (0x1000866, 0x1000865)
    templates = [room[round(t*RATE)-160:round(t*RATE)+1280] for t in (149.7561, 151.098)]
    starts = []
    for t in range(100, 1350):
        for i, cue in enumerate(cues):
            if cue in (rows[t][7], rows[t][11]) and cue not in (rows[t-1][7], rows[t-1][11]):
                starts.append((t, i))
    base = {1087: 62.84, 1088: 54.62, 1089: 54.58}[run]
    expected = ([(558+20*k, int(k % 4 != 0)) for k in range(40)] if run == 1088 else
                [(105+20*k+(k == 23), int(k % 4 != 3)) for k in range(24)])
    if starts != expected:
        raise ValueError(f'Unexpected beat pattern in {run}')
    results = []
    for t, i in starts:
        good, stamp = match(templates[i], town, base+t*.03343, .31, 2)
        other, _ = match(templates[1-i], town, stamp, .04, 2)
        off = 260 if rows[260][5] == 2 else 880
        silent, _ = match(templates[i], town, base+off*.03343, .31, 2)
        if good <= max(other, silent) or good < .25:
            raise ValueError(f'Unidentified beat at {t}')
        results.append((good, other, silent, stamp))
    m = np.asarray(results)
    gaps = np.diff([t for t, _ in starts])*.03343
    if np.max(np.abs(np.diff(m[:, 3])-gaps)) > .007:
        raise ValueError('Incorrect recorded beat spacing')
    print(f'R{run} {len(starts)} beats, median match {np.median(m[:, 0]):.3f}, '
          f'maximum stopped control {max(m[:, 2]):.3f}')

def bread(room, town, indoor, outdoor):
    scores = []
    for i in range(9):
        tap = 810+241*i
        cue, duration = (0x10008e3, 15) if i % 2 else (0x10008e4, 16)
        for t in range(tap-10, tap+180):
            wanted = cue if 6 <= t-tap < 6+duration else 0
            if (room[t][4:7] != town[t][4:7] or room[t][15] != town[t][15]
                    or room[t][8] != wanted or town[t][8] != wanted):
                raise ValueError(f'Bread box mismatch at {t}')
        seconds = (tap+6)*.03343
        start = round((91.58+seconds)*RATE)
        ref = indoor[start:start+7000]
        good, _ = match(ref, outdoor, 62.7+seconds, .5, 2)
        control, _ = match(ref, outdoor, 65.2+seconds, .5, 2)
        if not (good > .25 and good-control > .18):
            raise ValueError(f'Missing bread box sound at {tap}')
        scores.append((good, control))
    print(f'Nine lid sounds, minimum match {min(x for x, _ in scores):.3f}, '
          f'maximum control {max(y for _, y in scores):.3f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('root', type=Path)
    parser.add_argument('profiles', type=Path, nargs=8, help='A B C D U V Y Z trace folders')
    args = parser.parse_args()
    paths = dict(zip('ABCDUVYZ', args.profiles))

    def audio(run, n):
        return pcm(args.audio/f'a{run}{n}.pcm')

    for name, h in zip('UVYZ', 'ABCD'):
        saves(args.root/name, name)
        room = read(paths[h]/'Pa1090.bin', 2480)
        for i, run in enumerate((1087, 1088, 1089)):
            rows = read(paths[name]/f'Pa{run}.bin', 1660)
            tails = interactions(name, room, rows, i)
            if tails:
                print(f'R{run} known one-update handle difference {tails}')
            if name == 'U':
                beats(audio(1086, 'A'), audio(run, name), rows, run)
        print(f'{name} both switches or triggers, saves and pickup passed')
    bread(read(paths['B']/'Pa1091.bin', 3060), read(paths['V']/'Pa1091.bin', 3060),
          audio(1091, 'B'), audio(1091, 'V'))


if __name__ == '__main__':
    main()
