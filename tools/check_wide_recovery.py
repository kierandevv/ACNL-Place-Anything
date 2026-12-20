"""Compare wide supports blocked before and after model pool creation."""
import argparse
from pathlib import Path

from check_obstacle_recovery import check
from check_screen_turns import marked_frames


def audit(root, bits, run, reference=None):
    rows, retries, restored, phases = check(root, run, bits, None, budget=(208, 176), table=True)
    created = next(r[3] for r in rows if r[52])
    blocked = next(r[3] for r in rows if r[63])
    if (created, blocked) != ((91, 149), (96, 7), (99, 7), (93, 169))[bits]:
        raise ValueError(f'R{run} {bits} activation or obstruction changed')
    if reference is not None:
        if retries != reference[1] or any(a[5:8] != b[5:8] for a, b in zip(reference[0], rows)):
            raise ValueError(f'R{run} {bits} retries or player route changed')
    return rows, retries, restored, phases


def same_route(previous, current, label):
    def key(row):
        return row[5:8], row[10:13], row[17:27], row[51:53], row[56]
    if previous[1:] != current[1:]:
        raise ValueError(f'{label} phase totals changed')
    for a, b in zip(previous[0], current[0]):
        if key(a) != key(b):
            raise ValueError(f'{label} diverged at {a[3]}')


def picture(root, run, label, ffmpeg, *, missing=False, displaced=False):
    movie = root/f'azdense{label}/turn{run}.mkv'
    for t, frame in marked_frames(movie, ffmpeg, (3997, 4005, 4014)):
        # Top of the TV against the sky. Exclude the other set below.
        dark = (frame[:24, 140:196].max(axis=2) < 65).sum()
        if missing and t == 4005:
            if dark > 5:
                raise ValueError(f'R{run} did not reproduce the gap at {t}')
        elif dark < 20:
            raise ValueError(f'R{run} TV outline missing at {t}')
        if t == 4005:
            lamp = frame[196:240, 20:90].astype(int)
            purple = ((lamp[:, :, 2]-lamp[:, :, 1] > 30) & (lamp[:, :, 2] > 200)).sum()
            if (purple < 200) != displaced:
                raise ValueError(f'R{run} purple lamp changed at {t}, {purple} pixels')
        if t == 4014:
            table = frame[:32, 260:310].astype(int)
            orange = ((table[:, :, 0]-table[:, :, 2] > 45) & (table[:, :, 0] > 120)).sum()
            if (orange < 150) != displaced:
                raise ValueError(f'R{run} orange table changed at {t}, {orange} pixels')
        print(run, label, t, dark)


def lamp_gaps(root, ffmpeg):
    # Baseline failures at the upper right. Compare the exposed tabletop
    # with the dark shade and stand after the attachment loads.
    for label, before, after in (('B', 3560, 3576), ('C', 6540, 6549), ('D', 4366, 4379)):
        movie = root/f'azdense{label}/turn3360.mkv'
        for t, frame in marked_frames(movie, ffmpeg, (before, after)):
            dark = (frame[:53, 263:318].max(axis=2) < 110).sum()
            if (t == before and dark > 150) or (t == after and dark < 400):
                raise ValueError(f'R3360 {label} lamp gap changed at {t}')


def integrated(root, ffmpeg, bits, original, previous):
    floors = audit(root, bits, 3376, original)
    children = audit(root, bits, 3378, original)
    result = audit(root, bits, 3380, original)
    same_route(floors, result, f'integrated {bits}')
    if bits != 3:
        same_route(original, result, f'unchanged {bits}')
        same_route(original, children, f'child trial {bits}')
    else:
        if children[2:] != (4400, ((30, 0, 0, 0), (17, 41, 37, 14), (19, 6, 45, 7))):
            raise ValueError('Child-only trial changed')
        if result[2:] != (4389, ((30, 0, 0, 0), (30, 0, 0, 0), (31, 0, 0, 0))):
            raise ValueError('Wide support, nearby models or TV changed')
        if any(not (r[17] & r[19] & r[21] & r[25] & (1 << 21)) for r in result[0][2520:]):
            raise ValueError('TV lost registration, matrix, power or readiness')
        if ffmpeg:
            picture(root, 3380, 'D', ffmpeg)
            movie = root/'azdenseD/turn3380.mkv'
            for t, frame in marked_frames(movie, ffmpeg, (4366, 4379)):
                if (frame[:53, 263:318].max(axis=2) < 110).sum() < 250:
                    raise ValueError(f'R3380 D desk lamp missing at {t}')
    current = check(root, 3382, bits, None, budget=(208, 176))
    same_route(previous, current, f'integrated single {bits}')


def main(root, ffmpeg):
    if ffmpeg:
        lamp_gaps(root, ffmpeg)
    for bits in range(4):
        base = audit(root, bits, 3328)
        late = audit(root, bits, 3352, base)
        early = audit(root, bits, 3354, base)
        if late[1:] != early[1:]:
            raise ValueError(f'Unexpected difference between recovery triggers for {bits}')
        if bits in (1, 2) and late[1:] != base[1:]:
            raise ValueError(f'Early obstruction changed for {bits}')
        north = audit(root, bits, 3356, base)
        south = audit(root, bits, 3358, base)
        directional = audit(root, bits, 3360, base)
        same_route((north, base, base, south)[bits], directional, f'wide {bits}')
        for run in (3364, 3366):
            same_route(directional, audit(root, bits, run, base), f'queued TV {run} {bits}')
        for run in (3368, 3370):
            held = audit(root, bits, run, base)
            if bits != 3:
                same_route(directional, held, f'held TV {run} {bits}')
            elif held[2:] != (4406, ((30, 0, 0, 0), (16, 14, 18, 0), (21, 6, 16, 0))):
                raise ValueError(f'R{run} did not reproduce the displaced furniture')
        for run in (3372, 3374):
            reset = audit(root, bits, run, base)
            if run == 3372 and bits == 0:
                # Resetting the southbound approach also changes A's second
                # northward return. Totals match despite the different order.
                changed = [a[3] for a, b in zip(directional[0], reset[0])
                           if (a[10:13], a[17:27], a[51:53], a[56]) !=
                              (b[10:13], b[17:27], b[51:53], b[56])]
                if reset[1:] != directional[1:] or changed[:1] != [3945] or len(changed) != 2749:
                    raise ValueError('R3372 A return changed')
            elif bits != 3:
                same_route(directional, reset, f'queue reset {run} {bits}')
            elif reset[2:] != (4396, ((30, 0, 0, 0), (17, 13, 17, 14), (20, 15, 33, 0))):
                raise ValueError(f'R{run} return after queue reset changed')
        if bits == 3:
            missed = [r[3] for r in directional[0][2520:] if not (r[19] & r[25] & (1 << 21))]
            if missed != list(range(3999, 4011)) or directional[0][3984][63]:
                raise ValueError('D no longer reproduces the TV gap outside the queue')
            if ffmpeg:
                picture(root, 3360, 'D', ffmpeg, missing=True)
                picture(root, 3368, 'D', ffmpeg, displaced=True)
        # A and D approach the table only after the second pool is live.
        if bits in (0, 3):
            blocked, released = directional[3][1:]
            if directional[2] > base[2]+4 or released[3] or blocked[3] > 12:
                raise ValueError(f'Late support or TV interrupted for {bits}')
            for actual, old in zip((blocked, released), base[3][1:]):
                if actual[0] <= old[0] or any(x > y for x, y in zip(actual[1:], old[1:])):
                    raise ValueError(f'Wide recovery regression for {bits}')
        previous = check(root, 3334, bits, None, budget=(208, 176))
        current = check(root, 3362, bits, None, budget=(208, 176))
        same_route(previous, current, f'single {bits}')
        integrated(root, ffmpeg, bits, directional, previous)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
