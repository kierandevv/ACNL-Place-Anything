"""Check mixed-model admissions on repeated crossings after the 08:30 TV change."""
from collections import Counter
from pathlib import Path
import struct
import argparse

from check_mixed_registry import ROW, mask, mixed, point, verify_recovery


def screen(root, run, lab, ffmpeg):
    # A and C take the northbound approach with the TV at the top of the screen.
    from check_screen_turns import marked_frames
    movie = root/f'azdense{lab}/turn{run}.mkv'
    for t, f in marked_frames(movie, ffmpeg, (3988, 3995)):
        dark = int((f[18:32, 140:160].max(axis=2) < 120).sum())
        missing = run == 2904 and t == 3988
        if (missing and dark >= 100) or (not missing and dark < 200):
            raise ValueError(f'{movie} unexpected TV silhouette at {t}: {dark}')


def check(root, run, bits, lab, size):
    seed = root/('mix2891'+'UVYZ'[bits])
    verify_recovery(root, run, lab, seed, *mixed(root, bits))
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 6720]
    if ([r[3] for r in rows] != list(range(6720))
            or b'unmapped' in (root/f'wall{run}{lab}.log').read_bytes().lower()):
        raise ValueError(f'{path} incomplete or invalid trace')
    if (rows[560][48] or rows[565][48] != 2
            or not any(struct.pack('<3I', *r[45:48])[7:10] == bytes((8, 30, 0))
                       for r in rows[700:2520])):
        raise ValueError(f'{path} missed switch or clock boundary')
    statuses = Counter()
    gaps = Counter()
    seen = 0
    counts, openings = [], []
    for t, r in enumerate(rows[2520:]):
        live, actors, drawn, on, shade, ready = [mask(r, k) for k in (10, 17, 19, 21, 23, 25)]
        if (r[:3] != (bits+4, rows[0][1]+2520+t, 0) or r[15] or r[29]
                or live != actors or live.bit_count() != r[12].bit_count()
                or (ready | drawn) & ~live or live >> 48
                or r[27:29] != (148*1024, size*1024) or r[50] < 96*1024):
            raise ValueError(f'{path} registry or memory mismatch at {t}')
        lamps = ready & 0x5b5b5b5b5b5b
        expected = 0x555555555555*bits
        if (r[48] != 2 or r[49] != 0x2f28 or not ready & on & drawn & (1 << 21)
                or lamps & ((on ^ expected) | (shade ^ expected))):
            raise ValueError(f'{path} power mismatch at {t}')
        x, _, z = point(r, 5)
        south = (bits+t//420)%2 == 0
        if int(x//32) != 41 or (t%420 == 390 and not (z >= 1366 if south else z <= 730)):
            raise ValueError(f'{path} movement at {t}')
        for k in range(48):
            if abs(int(z//32)-21-2*(k//4)) <= 3 and not drawn & (1 << k):
                gaps[k] += 1
        if r[56]:
            statuses[r[56] & 255] += 1
        seen |= drawn
        counts.append(live.bit_count())
        openings.append(r[50])

    if seen.bit_count() != 48 or not statuses[0] or statuses.keys() - {0, 8, 53}:
        raise ValueError(f'{path} incomplete coverage or unexpected status {statuses}')
    metrics = (min(counts), counts[390::420].count(32), sum(gaps.values()), statuses[53])
    if min(openings) < (130208 if size == 240 else 134304):
        raise ValueError(f'{path} reduced stage margin')
    print(run, lab, metrics, min(openings), statuses[0])
    if run in (2908, 2910) and (statuses[0] != 152 or counts.count(31) != 152
                                or any(a == b == 31 for a, b in zip(counts, counts[1:]))):
        raise ValueError(f'{path} unexpected replacement sequence')
    if run == 2904 and bits%2 == 0:
        if metrics != (16, 9, 43, 24) or gaps != {6: 6, 7: 7, 8: 6, 9: 7, 10: 8, 11: 9}:
            raise ValueError(f'{path} failed to reproduce the smaller pool regression')
    elif metrics != ((25, 10, 0, 8) if run == 2902 and bits%2 == 0 else (31, 10, 0, 0)):
        raise ValueError(f'{path} unexpected coverage')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for index, label in enumerate('ABCD'):
        for number, kib in ((2902, 240), (2904, 236), (2908, 236), (2910, 240)):
            check(args.root, number, index, label, kib)
            if args.ffmpeg and label in 'AC':
                screen(args.root, number, label, args.ffmpeg)
