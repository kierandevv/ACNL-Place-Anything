"""Check saved desktop TV playback in paired private EUR WA captures."""
import argparse
from collections import Counter
from pathlib import Path
import subprocess

import numpy as np

from check_paired_lights import ROW, fixture, point, verify_recovery
from compare_pcm import RATE
from compare_receiver_audio import match


def capture(root, run, lab, side=0, *, model=None, centre=0, extended=False):
    on = model is not None or lab in 'AU'
    town = lab in 'UVYZ'
    seed = fixture(root, int(on), (model or 0x2f28, 0x2ba3))
    base = run if model is not None else 5600
    if extended:
        base = 5614  # R5624 reuses the last catalogue batch.
    verify_recovery(root, run, lab, root/f'mix{base}{lab}', *seed, count=2)
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    # A delayed house entry can shorten the second broadcast. Require the
    # complete capture and check each available sample in the comparison.
    end = min(5100, len(play)) if model is not None else 5100
    if extended:
        end = len(play)
    if len(rows) != (16000 if extended else 7000) or len(play) < end or end < 4000 or any(
            r[:2] != ('ABCDUVYZ'.index(lab), t) for t, r in enumerate(rows)):
        raise ValueError(f'Incomplete R{run} {lab}')
    actor = (1360, 112, 912) if town else (272, 0, 304)
    source = (actor[0]+centre, *actor[1:])
    for t in range(200, end):
        r = play[t]
        if (r[1] != play[t-1][1]+1 or r[2:5] != (0 if town else 3, t, 0)
                or r[31:33] != (6, 1)
                or point(r, 33) != actor or r[36:38] != (int(on), 2)
                or point(r, 5) != (actor[0]+side, actor[1], actor[2]+31)):
            raise ValueError(f'Unexpected test position or TV state {lab} {t}')
        if not on:
            if any(r[9:31]+r[38:43]):
                raise ValueError(f'Active TV in off control {lab} {t}')
            continue
        if (r[9] != 1 or not r[12] or r[29:31] != (3, int(town))
                or point(r, 13) != source or (model is not None and r[43] != model)):
            raise ValueError(f'Inactive or misplaced source {lab} {t}')
    return play


def verify(root, run, lab):
    play = capture(root, run, lab)
    if lab in 'BV':
        return
    gain = .135 if lab == 'U' and run == 5600 else .45
    for t in range(200, 5100):
        r = play[t]
        if (r[11] != 0x60c or r[10] != (play[t-1][10]+1) % 781
                or not np.allclose(point(r, 19), (.45, 1, gain), atol=1e-6, rtol=0)):
            raise ValueError(f'TV update or volume {lab} {t}')
    return [r[16:21]+r[22:24]+r[25:26] for r in play[200:5100]]


def audio(root, run, lab, ffmpeg):
    movie = root/f'azdense{lab}/turn{run}.mkv'
    raw = subprocess.check_output([ffmpeg, '-loglevel', 'error', '-i', str(movie),
                                   '-vn', '-ar', str(RATE), '-ac', '2', '-f', 's16le', 'pipe:1'])
    return np.frombuffer(raw, '<i2').reshape(-1, 2)


def compare(room, town, seconds=range(100, 224), lead=3, radius=.65):
    # Allow startup variation, then count only repeated sample-exact offsets.
    if min(len(room), len(town)) < seconds.stop*RATE:
        raise ValueError('Short recording')
    hits = []
    for second in seconds:
        start = second*RATE
        x = room[start:start+RATE//2].astype(float)
        if not np.ptp(x, axis=0).all():
            continue  # A quiet house with its TV off can be digitally silent.
        score, stamp = match(x, town, second-lead, radius)
        offset = round(stamp*RATE)
        y = town[offset:offset+len(x)]
        hits.append((offset-start, score, (x*y).sum(axis=0)/(x*x).sum(axis=0)))
    if not hits:
        return []
    lag = Counter(h[0] for h in hits).most_common(1)[0][0]
    return [gain for shift, score, gain in hits if shift == lag and score > .1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    for run in (5600, 5601):
        room, town, _, _ = [verify(args.root, run, n) for n in 'AUBV']
        if room != town:
            raise ValueError('Projection or distance mismatch')
        print(f'R{run} matched 4900 updates and both off controls')
        if args.ffmpeg:
            a, u, b, v = [audio(args.root, run, n, args.ffmpeg) for n in 'AUBV']
            hits = compare(a, u)
            controls = [len(compare(a, v)), len(compare(b, u))]
            print(run, len(hits), controls, np.median(hits, axis=0))
            if len(hits) <= max(controls) or (run == 5601 and len(hits) < 40):
                raise ValueError('Insufficient programme matches')


if __name__ == '__main__':
    main()
