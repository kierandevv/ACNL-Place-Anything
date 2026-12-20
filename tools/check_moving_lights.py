"""Check moving independent lamps and picking one up in private EUR WA recordings."""
import argparse
from pathlib import Path

from check_separate_lights import (
    ROW, TWINS, check_source, marked_frames, point, separated, verify_recovery,
)


def check_rejected(root):
    # R2849 C rejected both eastward pushes. Keep the failed approach as
    # a separate check for light drift during a cancelled windup.
    verify_recovery(root, 2849, 'C', root/'twin2834Y', *separated(root, 2, True), count=2)
    path = root/'azdenseC/user/sdmc/Vapecord/Pa2849.bin'
    rows = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 600]
    level = .32*(256**2-159**2)/(256**2-128**2)
    for start in (302, 482):
        if rows[start][31] != 162 or rows[start+11][31] != 159:
            raise ValueError('Missing rejected push')
        for t in range(start, start+25):
            r = rows[t]
            if (r[3] != t or r[56] > 6 or point(r, 29)[0] != 1233
                    or point(r, 11) != (1264, 112, 944) or r[48] or r[50] != TWINS[0]):
                raise ValueError('Rejected push changed position or inventory')
            check_source(r, False, True, 1392, 0, 944, (level, 0, level))


def check_dialogue(root, capture, lab, bits, moving):
    # Wisp intercepted A before the grip in R2852 C and R2853 D. No movement or
    # transfer should begin while the player is answering the dialogue.
    verify_recovery(root, capture, lab, root/('north2851'+'UVYZ'[bits]),
                    *separated(root, bits, True, north=True), count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{capture}.bin'
    samples = [r for r in ROW.iter_unpack(path.read_bytes()) if r[3] < 300]
    if samples[269][30] != 15 or samples[270][4] != 1:
        raise ValueError('Missing dialogue input')
    for t in range(269, 300):
        r = samples[t]
        if (r[3] != t or r[31] != 12 or r[56] or r[48] or r[50] != TWINS[moving]
                or point(r, 11) != (1296, 112, 880) or point(r, 21) != (1296, 112, 1008)):
            raise ValueError('Dialogue started a grab or changed the furniture')


def check(root, run, bits, ffmpeg):
    lab = 'ABCD'[bits]
    # The first captures are checked separately above.
    capture = {(2849, 'C'): 2850, (2852, 'C'): 2854, (2853, 'D'): 2855}.get((run, lab), run)
    seed = 'UVYZ'[bits]
    north = run >= 2851
    axis = 2 if north else 0
    centre = 944 if north else 1328
    folder = 'north2851' if north else 'twin2834'
    base = root/f'azdense{lab}'
    verify_recovery(root, capture, lab, root/f'{folder}{seed}',
                    *separated(root, bits, True, north=north), count=2)
    rows = ROW.iter_unpack((base/f'user/sdmc/Vapecord/Pa{capture}.bin').read_bytes())
    samples = [r for r in rows if r[3] < 1200]
    if [r[3] for r in samples] != list(range(1200)):
        raise ValueError(f'{run} {lab} incomplete slide')
    single = run in (2849, 2853)
    moving = 0 if run in (2846, 2848, 2852) or (single and bits == 2) else 1
    start = 10+moving*10
    sign = 1 if moving else -1
    initial = centre+sign*64
    stationary = centre-sign*64
    route = []
    motion = []
    merged = []
    for t in range(200, 1200):
        r = samples[t]
        pair = r[17] and r[17] != r[18] and r[8] == r[18]
        if (r[0] != 4+bits or r[2] or not r[8] or r[46] >> 24 != 22
                or (single and (r[17] or r[18])) or (not single and not pair)):
            raise ValueError(f'{run} {lab} scene at {t}')
        picked = t >= 1041
        if (r[48:51] != ((4, 0xfff8, 0x7ffe) if picked else (0, 0xfffc, TWINS[moving]))):
            raise ValueError(f'{run} {lab} pocket or reservation at {t}')
        route.append((*r[5:8], r[9], *r[30:32], *r[start+1:start+4]))
        if run == 2844 and bits & 2 and not picked and not r[51]:
            merged.append(t)
        if north and r[54]:
            raise ValueError(f'{run} {lab} rejected slide {r[54]} at {t}')
        player = list(point(r, 5))
        if run >= 2847:
            expected_pos = point(r, 37)[0] if r[56] > 6 else player[axis]
            player[axis] = point(r, 29)[0]
            if player[axis] != expected_pos:
                raise ValueError(f'{run} {lab} step reference at {t}')
            if not picked:
                # Subtract the two fixture centres to compare orthogonal
                # slides without rounding away sub-tile root motion.
                motion.append((player[axis]-centre, point(r, start+1)[axis]-centre,
                               point(r, 5)[axis]-centre, r[30], r[31]))
        combined = [0., 0., 0.]
        for k, slot in enumerate((10, 20)):
            on = (bits >> k) & 1
            removed = k == moving and t >= 1048
            at = point(r, slot+1)[axis] if k == moving else stationary
            x, z = (1296, at) if north else (at, 944)
            if removed:
                if r[slot]:
                    raise ValueError(f'{run} {lab} actor after pickup')
            elif (not r[slot] or r[(27, 63)[k]] != TWINS[k] or point(r, slot+1) != (x, 112, z)
                  or r[slot+4:slot+6] != (on, on)):
                raise ValueError(f'{run} {lab} actor {k} at {t}')
            if run == 2844:
                continue
            active = on and not (picked and k == moving)
            d2 = (x-player[0])**2+(z-player[2])**2
            level = .32*min(1, (256**2-d2)/(256**2-128**2))
            tint = (level, 0, level) if k else (0, level, 0)
            if single:
                if active:
                    combined = [a+b for a, b in zip(combined, tint)]
                continue
            check_source(r, k, active, x, 0, z, tint)
            end = point(r, 52 if k else 36)[0]
            expected = 100 if active else max(0, 10*(1050-t)) if on else 0
            if end != expected:
                raise ValueError(f'{run} {lab} fade at {t}')
        if single:
            # In D the player stays on the moving lamp's side until pickup.
            target = point(r, start+1)[axis] if bits == 3 and not picked else stationary
            x, z = (1296, target) if north else (target, 944)
            check_source(r, False, bits, x, 0, z, combined)
    if run >= 2845 and bits & (1 if moving else 2):
        channel = 39 if moving else 38 if single else 60
        levels = [point(r, channel)[0] for r in samples]
        for begin in (308, 848):
            steps = [abs(levels[t]-levels[t-1]) for t in range(begin, begin+26)]
            if run >= 2847 and (max(steps) > .005 or abs(levels[begin+25]-levels[begin-1]) < .057):
                raise ValueError('Stationary light skipped or flattened the slide fade')
            print(capture, lab, begin, 'peak intensity step', round(max(steps), 6))
    for i, offset in enumerate((0, 32, 64, 32, 0)):
        if point(samples[260+i*180], start+1)[axis] != initial-sign*offset:
            raise ValueError(f'{run} {lab} incorrect stop {i}')
    if merged != (list(range(490, 690)) if run == 2844 and bits & 2 else []):
        raise ValueError(f'{run} {lab} unexpected pre-fix merge')
    changes = [(t, samples[t][31]) for t in range(201, 1200)
               if samples[t][31] != samples[t-1][31]]
    expected_clips = [(272, 159)]
    for i in range(4):
        t = 302+180*i
        expected_clips.extend(((t, 162 if i < 2 else 160), (t+6, 163 if i < 2 else 161),
                               (t+31, 159)))
    if changes != expected_clips+[(952, 12), (1042, 37), (1068, 12)]:
        raise ValueError(f'{run} {lab} player clips changed')
    ticks = [t+j for t in (308, 488, 668, 848, 1040) for j in range(-1, 26)]
    frames = 0
    if bits == 3 and run in (2844, 2845):
        ticks.append(580)
    for t, frame in marked_frames(base/f'turn{capture}.mkv', ffmpeg, ticks):
        frames += 1
        if t == 580:
            left = frame[143:163, :38, 1].mean()
            right = frame[143:163, 100:138, 1].mean()
            print(run, 'green under stationary and moving lamp', round(left, 2), round(right, 2))
            if (left-right)*(1 if run == 2845 else -1) < 20:
                raise ValueError('Light distribution on snow changed')
    print(capture, lab, 'marked', frames, 'merged updates', len(merged))
    return route, motion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    check_rejected(args.root)
    check_dialogue(args.root, 2852, 'C', 2, 0)
    check_dialogue(args.root, 2853, 'D', 3, 1)
    baseline = {}
    reference = {}
    for run in (2844, 2845, 2846, 2847, 2848, 2849, 2851, 2852, 2853):
        routes = [check(args.root, run, bits, args.ffmpeg) for bits in range(4)]
        for bits, (route, motion) in enumerate(routes):
            left = run in (2846, 2848, 2852) or (run in (2849, 2853) and bits == 2)
            if motion:
                expected = reference.setdefault(left, motion)
                if len(motion) != len(expected) or any(
                        abs(a-b) > .0001 for row, ref in zip(motion, expected)
                        for a, b in zip(row, ref)):
                    raise ValueError(f'{run} {bits} axis or power changed the slide')
            if baseline.setdefault((run >= 2851, left), route) != route:
                raise ValueError(f'{run} power or lighting changed motion')


if __name__ == '__main__':
    main()
