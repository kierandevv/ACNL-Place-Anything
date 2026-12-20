"""Check moving independent lamps and picking one up in private EUR WA recordings."""
import argparse
from pathlib import Path

from check_separate_lights import (
    ROW, TWINS, check_source, marked_frames, point, separated, verify_recovery,
)


def check(root, run, bits, ffmpeg):
    lab = 'ABCD'[bits]
    seed = 'UVYZ'[bits]
    base = root/f'azdense{lab}'
    verify_recovery(root, run, lab, root/f'twin2834{seed}', *separated(root, bits, True), count=2)
    rows = ROW.iter_unpack((base/f'user/sdmc/Vapecord/Pa{run}.bin').read_bytes())
    samples = [r for r in rows if r[3] < 1200]
    if [r[3] for r in samples] != list(range(1200)):
        raise ValueError(f'{run} {lab} incomplete slide')
    moving = 0 if run == 2846 else 1
    start = 10+moving*10
    sign = 1 if moving else -1
    initial = 1328+sign*64
    route = []
    merged = []
    for t in range(200, 1200):
        r = samples[t]
        if (r[0] != 4+bits or r[2] or not r[17] or r[17] == r[18] or r[8] != r[18]
                or r[46] >> 24 != 22):
            raise ValueError(f'{run} {lab} scene at {t}')
        picked = t >= 1041
        if (r[48:51] != ((4, 0xfff8, 0x7ffe) if picked else (0, 0xfffc, TWINS[moving]))):
            raise ValueError(f'{run} {lab} pocket or reservation at {t}')
        route.append((*r[5:8], r[9], *r[30:32], *r[start+1:start+4]))
        if run == 2844 and bits & 2 and not picked and not r[51]:
            merged.append(t)
        for k, slot in enumerate((10, 20)):
            on = (bits >> k) & 1
            removed = k == moving and t >= 1048
            x = point(r, slot+1)[0] if k == moving else 1392-128*moving
            if removed:
                if r[slot]:
                    raise ValueError(f'{run} {lab} actor after pickup')
            elif (not r[slot] or r[(27, 63)[k]] != TWINS[k] or point(r, slot+1) != (x, 112, 944)
                  or r[slot+4:slot+6] != (on, on)):
                raise ValueError(f'{run} {lab} actor {k} at {t}')
            if run == 2844:
                continue
            active = on and not (picked and k == moving)
            # Outside the four-tile inner radius the existing streaming
            # fade follows the resident's world position, not the camera.
            px, _, pz = point(r, 5)
            d2 = (x-px)**2+(944-pz)**2
            level = .32*min(1, (256**2-d2)/(256**2-128**2))
            tint = (level, 0, level) if k else (0, level, 0)
            check_source(r, k, active, x, 0, 944, tint)
            end = point(r, 52 if k else 36)[0]
            expected = 100 if active else max(0, 10*(1050-t)) if on else 0
            if end != expected:
                raise ValueError(f'{run} {lab} fade at {t}')
    for i, offset in enumerate((0, 32, 64, 32, 0)):
        if point(samples[260+i*180], start+1)[0] != initial-sign*offset:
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
    for t, frame in marked_frames(base/f'turn{run}.mkv', ffmpeg, ticks):
        frames += 1
        if t == 580:
            left = frame[143:163, :38, 1].mean()
            right = frame[143:163, 100:138, 1].mean()
            print(run, 'green under stationary and moving lamp', round(left, 2), round(right, 2))
            if (left-right)*(1 if run == 2845 else -1) < 20:
                raise ValueError('Light distribution on snow changed')
    print(run, lab, 'marked', frames, 'merged updates', len(merged))
    return route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    baseline = None
    for run in (2844, 2845, 2846):
        routes = [check(args.root, run, bits, args.ffmpeg) for bits in range(4)]
        if any(route != routes[0] for route in routes[1:]):
            raise ValueError(f'{run} power affected motion')
        if run == 2844:
            baseline = routes[0]
        if run == 2845 and baseline != routes[0]:
            raise ValueError('The fix changed motion')


if __name__ == '__main__':
    main()
