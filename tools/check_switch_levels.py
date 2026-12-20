"""Verify applied switch levels in private EUR WA traces and isolated recordings."""
import argparse
from itertools import groupby
from math import isclose
from pathlib import Path

from check_paired_lights import ROW, fixture, point, verify_recovery


ITEMS = (0x2c7e, 0x2faa, 0x2e61, 0x302e)
CUES = ((0x95f, 0x879), (0x95f, 0x879), (0x874, 0x873), (0x9d5, 0x9d4))
PRESSES = range(400, 4301, 300)


def check_level(row, item, cue):
    initial = {0x874: 34, 0x9d5: 34, 0x9d4: 74}.get(cue, 64)/127
    gain, surround = (.97651094, .79375517) if item == 0x302e else (1, .93493253)
    if (not row[23] or row[24] or row[25] != 0x1000000+cue or row[52] != row[25]
            or row[56:58] != (0, 0)):
        raise ValueError(f'Unexpected live voice {item:04X} at {row[3]}')
    # SoundObjBase scale, distance and final volume, followed by the live
    # BasicSound target, archive level, pan, pitch and surround pan.
    values = (*point(row, 12), point(row, 54)[1], *point(row, 58), point(row, 39)[0])
    expected = (1, gain, gain, gain, initial, 0, 1, surround)
    if not all(isclose(x, y, abs_tol=1e-6) for x, y in zip(values, expected, strict=True)):
        raise ValueError(f'Unexpected mix {item:04X} at {row[3]} {values}')


def check(root, index, lab, run):
    item = ITEMS[index]
    town = lab in 'UVYZ'
    verify_recovery(root, run, lab, root/f'mix5630{lab}', *fixture(root, 1, (item,)), count=1)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if len(rows) != 7000 or len(play) < 4500 or any(
            r[:2] != ('ABCDUVYZ'.index(lab), t) for t, r in enumerate(rows)):
        raise ValueError(f'Incomplete {lab}')
    actor = (1360, 112, 912) if town else (272, 0, 304)
    player = (*actor[:2], actor[2]+(63 if item == 0x302e else 31))
    on = True
    for t in range(250, 4500):
        r = play[t]
        if t-3 in PRESSES:
            on = not on
        if (r[1] != play[t-1][1]+1 or r[2:5] != (0 if town else 3, t, 0)
                or r[43:45] != (item, int(t in PRESSES)) or r[32] != 1
                or point(r, 9)[2] != actor[1] or point(r, 5) != player or point(r, 33) != actor
                or r[36:38] != (on, 2) or not r[38]):
            raise ValueError(f'Position, input or power mismatch {lab} {t}')
    groups = [list(g) for active, g in groupby(play[250:4500], lambda r: bool(r[23] or r[24])) if active]
    if len(groups) != len(PRESSES):
        raise ValueError(f'Missing or extra sound in {lab}')
    for i, (press, group) in enumerate(zip(PRESSES, groups)):
        if group[0][3] != press+3:
            raise ValueError(f'Late or early switch {lab} {press}')
        expected = ((7, 36), (7, 36), (7, 27), (7, 28))[index][i % 2]
        if abs(len(group)-expected) > 2:
            raise ValueError(f'Unexpected handle duration {lab} {press}')
        for row in group:
            check_level(row, item, CUES[index][i % 2])
    return [len(g) for g in groups]


def waveforms(audio, count):
    from compare_pcm import RATE, isolated_ranges
    import numpy as np

    plays = isolated_ranges(audio, count, gap=.8)
    if any(abs((b.start-a.start)/RATE-10) > .15 for a, b in zip(plays, plays[1:])):
        raise ValueError('Unexpected switch spacing')
    variants = {}
    for k, span in enumerate(plays):
        wave = audio[span]
        key = (k % 2, len(wave))
        if key in variants and not np.array_equal(variants[key], wave):
            raise ValueError(f'Inconsistent switch waveform {key}')
        variants[key] = wave
    return variants


def compare_audio(root, ffmpeg, index, a, b):
    import numpy as np
    from check_saved_tv import audio

    # The large cake's off sequence varies the delay before the second note.
    # Require every variant on both sides, without requiring the same order.
    lengths = (({6836}, {37747}), ({6836}, {37747}), ({6077}, {27762}),
               ({6615, 6935, 7255, 7575}, {27733}))[index]
    expected = {(phase, size) for phase, sizes in enumerate(lengths) for size in sizes}
    room, town = [waveforms(audio(root, 5632, lab, ffmpeg), len(PRESSES)) for lab in (a, b)]
    if room.keys() != expected or town.keys() != expected:
        raise ValueError(f'Missing or unexpected variant {room.keys()} {town.keys()}')
    for key in sorted(expected):
        if not np.array_equal(room[key], town[key]):
            raise ValueError(f'Stereo mismatch for {ITEMS[index]:04X} {key}')
        print(f'{ITEMS[index]:04X}', key, int(np.abs(room[key].astype(int)).max()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for i, (a, b) in enumerate(zip('ABCD', 'UVYZ')):
        for run in (5631, 5632):
            room, town = [check(args.root, i, lab, run) for lab in (a, b)]
            print(run, f'{ITEMS[i]:04X}', room, town)
        if args.ffmpeg:
            compare_audio(args.root, args.ffmpeg, i, a, b)


if __name__ == '__main__':
    main()
