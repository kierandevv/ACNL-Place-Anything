"""Check electronic power and match short effects in private Azahar recordings."""
import argparse
from pathlib import Path

from compare_eject import read
from compare_pcm import RATE, read as pcm
from compare_receiver_audio import excerpt, match

SPAN = 1160
ELECTRONICS = (0x2d66, 0x2ff5, 0x2c68, 0x2d24, 0x2d56, 0x2d64, 0x2d68,
               0x3017, 0x3018, 0x304a, 0x304b, 0x3080, 0x30b5, 0x2c7c)
EFFECTS = (0x2bab, 0x2c75, 0x2c7c, 0x302e, 0x2d66, 0x2ff5, 0x2ca0,
           0x2d02, 0x2d06, 0x2e5e, 0x2e5f, 0x2e61, 0x2edf, 0x30b4)
REPEAT = (0x2e5e, 0x2e61, 0x30b4, 0x2d02, 0x2bab, 0x2c75, 0x302e, 0x2c7c)
LOOPS = {0x2d66: 0x1000945, 0x2ff5: 0x10009bd}


def compare(room, town, item, electronic):
    for rows in (room, town):
        if rows[330][2] != item or rows[1061][2] != item or rows[-1][2] != item:
            raise ValueError(f'{item:04X} missing item transfer')
        for t in range(530, 1060):
            r = rows[t]
            if r[0] != item or r[2] != 0x7ffe or r[13] != 2:
                raise ValueError(f'{item:04X} actor or pocket at {t}')
            if electronic:
                expected = int(646 <= t < 836) ^ int(item == 0x2c7c)
                if r[8] != expected or (r[3] & 255) != expected:
                    raise ValueError(f'{item:04X} incorrect power at {t}')
                if item in LOOPS:
                    playing = 647 <= t < 837
                    if r[11] != (LOOPS[item] if playing else 0) or bool(r[5]) != playing:
                        raise ValueError(f'{item:04X} loop at {t}')
    for t in range(630, 1060):
        a, b = room[t], town[t]
        if a[7:9] != b[7:9] or a[12] != b[12]:
            raise ValueError(f'{item:04X} grip or switch mismatch at {t}')


def clip(recording, slot, tick, anchor, width):
    start = round((anchor + (SPAN*slot+tick)*.03343)*RATE)
    return excerpt(recording, start, width)


def score(ref, recording, slot, tick, anchor):
    start = anchor + (SPAN*slot+tick)*.03343
    good, _ = match(ref, recording, start, .25, 2)
    control, _ = match(ref, recording, start-10, .25, 2)
    return good, control


def stream(rows, item):
    for t in (850, 1830):
        if rows[t][8] != 999 or rows[t][4] or rows[t][5]:
            raise ValueError('Device remained active out of range')
    for start, end, power in ((535, 700, 0), (960, 1326, 0), (1327, 1700, 1),
                              (1960, 2406, 1), (2420, 2800, 0)):
        for t in range(start, end):
            r = rows[t]
            if (r[0] != item or r[2] != 0x7ffe or r[8] != power or (r[3] & 255) != power
                    or (LOOPS[item] in (r[6], r[11])) != bool(power)):
                raise ValueError(f'Unexpected streamed switch or loop at {t}')
    if rows[2801][2] != item:
        raise ValueError('Missing streamed pickup')


def cold_rows(rows, step, item):
    active = (item == 0x2ff5) ^ (step == 1)
    # Report start latency separately from persistence. The first
    # powered update can precede the audio manager granting the loop.
    loop = LOOPS[item]
    if step < 3 and active:
        onset = next((t for t in range(746, 1560) if loop in rows[t][12:14]), None)
        if onset is None:
            raise ValueError('Device never started its loop')
        print(f'{item:04X} R{1052+step} loop start delay {onset-746} updates')
    else:
        onset = None
    for t in range(600, 1560):
        r = rows[t]
        present = step < 3 or (step == 3 and t < 741)
        state = int(active if step == 3 or t >= 746 else
                    (not active if step else False))
        pocket = 0x7ffe if present else item
        if (r[0] != item or r[2] != pocket or r[6].bit_count() != 30+present
                or tuple(r[8:11]) != ((1, 159, item) if present else (0, 999, 0))):
            raise ValueError(f'Unexpected device ownership at {t}')
        if present:
            if r[11] != state or (r[4] & 255) != state or r[5] >> 16 != state*257:
                raise ValueError(f'Incorrect device power after boot {step} at {t}')
            sounding = t >= onset if onset is not None else (not active and step in (1, 2) and t <= 746)
            if step == 3:
                sounding = active
            if (loop in r[12:14]) != sounding:
                raise ValueError(f'Incorrect device loop at {t}')
    if step < 4:
        if rows[1560][7] != 8 or rows[-1][15] != 1560:
            raise ValueError('Missing save input')
    elif any(r[7] or r[15] for r in rows):
        raise ValueError('Final boot must be passive')


def cold(root, u, v):
    import struct
    from service_saves import snapshot
    from check_layout import fingerprint

    for name, folder, item in (('U', u, 0x2d66), ('V', v, 0x2ff5)):
        base = root/name
        key = fingerprint((base/'before'/'garden_plus.dat').read_bytes()[0x5646:0x5646+44])
        last, initial, original, journal = snapshot(base/'before', key, 27, 30)
        for step in range(5):
            run = 1052+step
            d = base/str(run)
            placed = step < 3
            garden, inv, raw, pending = snapshot(d, key, min(28+step, 31), 30+placed)
            payload = bytearray(original[12:-4])
            expected = initial.copy()
            pockets = bytearray(initial['Player 1 pockets'])
            dresser = bytearray(initial['Player 1 dresser'])
            struct.pack_into('<I', pockets, 48, 0x7ffe if placed else item)
            if placed:
                power = ((0, 2, 1) if name == 'U' else (2, 1, 2))[step]
                struct.pack_into('<I6B', payload, 10, item, 41, 27, power << 2, 12, 159, 112)
                struct.pack_into('<I', dresser, 159*4, item)
            expected['Player 1 pockets'] = bytes(pockets)
            expected['Player 1 dresser'] = bytes(dresser)
            if inv != expected or raw[12:-4] != payload:
                raise ValueError(f'Changed layout or inventory in {name} at {run}')
            if step < 4:
                if garden == last or pending[1816:1824] != garden[0xa0:0xa4]+garden[0x6c28:0x6c2c]:
                    raise ValueError('Missing or incorrectly stamped switch save')
                if (d/f'Outdoor-{key:08X}-{journal[8] & 1}.bin').read_bytes() != journal[:1816]:
                    raise ValueError('Changed fallback')
            elif pending != journal:
                raise ValueError('Unnecessary layout write')
            cold_rows(read(folder/f'Pa{run}.bin', 1800), step, item)
            last, journal = garden, pending
    print('Electronic power, sound and inventory verified through five boots per town')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    parser.add_argument('--cold', nargs=3, type=Path, metavar=('ROOT', 'U', 'V'))
    args = parser.parse_args()
    if args.cold:
        cold(*args.cold)
    profiles = dict(zip('ABCD', args.profiles))

    def audio(run, key):
        return pcm(args.audio/f'a{run}{key}.pcm')

    for side, pair in enumerate(('BD', 'AC')):
        data = [read(profiles[k]/'Pa1051.bin', SPAN*7) for k in pair]
        for slot, item in enumerate(ELECTRONICS[side::2]):
            room, town = (a[slot*SPAN:(slot+1)*SPAN] for a in data)
            compare(room, town, item, True)
            if any(x[10] != y[10] for x, y in zip(room, town)):
                raise ValueError('Different initial or current switch flags')
        for k in pair:
            stream(read(profiles[k]/'Pa1050.bin', 3080), ELECTRONICS[side])

    trials = {}
    for run, ids in ((1044, EFFECTS), (1046, ELECTRONICS), (1047, REPEAT)):
        for side, pair in enumerate(('BD', 'AC')):
            data = [read(profiles[k]/f'Pa{run}.bin', SPAN*len(ids)//2) for k in pair]
            for slot, item in enumerate(ids[side::2]):
                if run == 1044 and side and slot >= 4:
                    continue  # Room action 42 interrupted the sequence. Use the fresh R1047 run.
                rows = [a[slot*SPAN:(slot+1)*SPAN] for a in data]
                compare(*rows, item, run == 1046)
                trials[item] = run, pair, slot
    print('13 electronic switches and candle control verified')

    clips = {
        0x2bab: ((694, 91.39, 3600), (919, 91.39, 3600)),
        0x2c75: ((538, 91.39, 800), (694, 91.4, 800)),
        0x302e: ((646, 91.46, 2600), (836, 91.42, 2600)),
        0x2d66: ((646, 91.61, 2500), (683, 91.52, 2500), (836, 91.48, 2500)),
        0x2ff5: ((646, 91.45, 2500), (683, 91.55, 2500), (836, 91.40, 2500)),
    }
    for item in EFFECTS:
        run, pair, slot = trials[item]
        if item in clips:
            run = 1046 if item in LOOPS else 1044
            slot = 1 if item == 0x302e else 0
            pair = 'BD' if item in (0x2bab, 0x2d66) else 'AC'
            refs = [(t, clip(audio(run, pair[0]), slot, t, anchor, width))
                    for t, anchor, width in clips[item]]
        else:
            refs = [(646, clip(audio(1044, 'B'), 4, 646, 91.556, 15000)),
                    (836, clip(audio(1044, 'A'), 3, 836, 91.488, 15000))]
        anchor = 63.95 if (item in (0x2d02, 0x2c7c)) else 63.45 if item == 0x2e61 else 62.7
        scores = [score(ref, audio(run, pair[1]), slot, t, anchor) for t, ref in refs]
        if any(good < .2 or good-control < .12 for good, control in scores):
            raise ValueError(f'{item:04X} effect not identified')
        print(f'{item:04X} {run} {slot}', [(round(x, 3), round(y, 3)) for x, y in scores])


if __name__ == '__main__':
    main()
