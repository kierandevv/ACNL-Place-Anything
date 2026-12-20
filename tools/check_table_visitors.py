"""Audit 760 KiB table routes with a controlled visitor and native wandering actors."""
import argparse
from pathlib import Path

from check_mixed_registry import PREFIX
from check_mixed_tables import mask, point, read_tables, tables
from check_obstacle_recovery import phase
from check_screen_turns import marked_frames


# Retain interrupted routes as observations. Their full-stop counts cannot
# be used to compare memory policies against an uninterrupted walk.
MISSED = {
    (3808, 'A'): tuple(range(4170, 6720, 420)),
    (3810, 'V'): tuple(range(5430, 6720, 420)),
    (3810, 'Y'): (3750,), (3810, 'Z'): (6270,),
    (3816, 'A'): tuple(range(4590, 6720, 420)),
    (3816, 'C'): (5430, 5850, 6690), (3816, 'D'): (3330,),
    (3818, 'U'): (6270,), (3818, 'V'): (5010, 6270, 6690),
}


def trial(root, run, bits):
    label = ('UVYZ' if run % 4 else 'ABCD')[bits]
    missed = MISSED.get((run, label), ())
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    rows, links, _, seen = read_tables(root, run, bits, label, 760, secondary, pressure,
                                      missed_stops=missed)
    target = 34 if bits < 2 else 10
    position = (1392, 1200 if bits < 2 else 816)
    blocked = 3 << target
    if not links or not any(r[61] == 513+target for r in rows[:4200]):
        raise ValueError(f'R{run} {label} missing attachment or visitor check')
    for t, r in enumerate(rows):
        expected = position if t < 4200 else (0, 0)
        if point(r, 57)[:2] != expected or (t < 4200 and mask(r, 10) & blocked):
            raise ValueError(f'R{run} {label} visitor overlap at {t}')
        if t >= 110 and (r[44] != 1177052 or r[54] != 398812 or r[50] < 96*1024):
            raise ValueError(f'R{run} {label} changed heap reserve at {t}')
    ready = next((r[3] for r in rows[4200:] if mask(r, 19) & mask(r, 25) & blocked == blocked), None)
    others = {r[61] for r in rows if r[61] and r[61] != 513+target}
    phases = (phase(rows[110:420], blocked), phase(rows[420:710], blocked),
              phase(rows[2520:4200], blocked), phase(rows[4200:]))
    print(run, label, len(missed), sorted(others), seen, ready, *phases)
    return rows, phases, ready, others


def native_contact(root, label, rows, record, refused, clear, live):
    # These floor pieces each occupy one tile. Record the nearest sampled
    # position only. The nearest actor may change during a crossing.
    layout = tables(root, 'UVYZ'.index(label))[1][PREFIX+'-0.bin']
    offset = 12 + 10*record
    x, z = layout[offset+4:offset+6]
    bit = 1 << record

    def touching(r):
        px, pz = point(r, 13)[:2]
        return (32*x-15.5 < px < 32*(x+1)+15.5 and
                32*z-15.5 < pz < 32*(z+1)+15.5)

    if (rows[refused][61] != 513+record
            or next(r[3] for r in rows[refused:] if not touching(r)) != clear
            or any(mask(r, 10) & bit for r in rows[refused:live])
            or not mask(rows[live], 10) & bit or touching(rows[live])
            or not mask(rows[live+1], 19) & mask(rows[live+1], 25) & bit):
        raise ValueError(f'R3810 {label} unexpected contact at {record}')


def picture(root, run, ffmpeg, *, lost=False):
    # Use the dark bezel, since the programme varies by start time.
    movie = root/f'azdenseB/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (5664, 5670, 5682)):
        dark = (frame[:33, 142:181].max(axis=2) < 60).sum()
        if lost and t > 5664:
            if dark:
                raise ValueError(f'R{run} B did not reproduce the missing TV at {t}')
        elif dark < 50:
            raise ValueError(f'R{run} B missing TV bezel at {t}')


def main(root, ffmpeg):
    for run in (3808, 3810, 3816, 3818, 3820, 3822, 3824, 3826):
        for bits in range(4):
            rows, phases, ready, others = trial(root, run, bits)
            if run >= 3820 and (others or ready is None):
                raise ValueError(f'R{run} {bits} controlled route changed')
            if run == 3808 and bits == 1:
                missing = [r[3] for r in rows[5664:5698]
                           if not (mask(r, 19) & mask(r, 25) & (1 << 21))]
                if missing != list(range(5667, 5695)):
                    raise ValueError('TV loss interval changed')
            if run == 3810:
                for record, refused, clear, live in (
                        ((13, 3059, 3069, 3118),), (),
                        ((44, 5248, 5269, 5273), (45, 5249, 5269, 5275)),
                        ((41, 3137, 3314, 3316),))[bits]:
                    native_contact(root, 'UVYZ'[bits], rows, record, refused, clear, live)
    if ffmpeg:
        picture(root, 3788, ffmpeg)
        picture(root, 3808, ffmpeg, lost=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
