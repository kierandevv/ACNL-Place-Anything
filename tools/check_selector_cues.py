"""Compare selector cue reads on isolated EUR WA Azahar recordings."""
import argparse
from pathlib import Path

from check_stereo_menu import ITEMS, capture

CUES = {0x398, 0x392, 0x38e, 0x38f, 0x3c0, 0x3c1, 0x3aa, 0x3a8, *range(0x4f7, 0x502)}


def levels(rows):
    result = {}
    for t in range(280, 1300):
        r = rows[t]
        if r[3] != t or r[16] > 32:
            raise ValueError(f'Incomplete audio trace at {t}')
        for cue in CUES.intersection((r[17:32]+r[38:55])[:r[16]]):
            result.setdefault(cue, set()).add(t)
    if 305 not in result.get(0x4f7, set()) or 0x392 not in result:
        raise ValueError('Selector did not open and close')
    return result


def check(room, town):
    if any((room[t][63] ^ town[t][63]) & 0xffff for t in range(280, 1300)):
        raise ValueError('Mismatched input')
    a, b = levels(room), levels(town)
    if a.keys() != b.keys():
        raise ValueError(f'Different cues {a.keys() ^ b.keys()}')
    if (room[520][63] & 0xffff) == 256:
        expected = {436, 521, 525, 621, 625, 721, *range(732, 745, 3), 851, *range(862, 875, 3)}
        for trace in (a, b):
            if not expected <= trace[0x4fa]:
                raise ValueError('Missing D-pad tick')

    def starts(ticks):
        # The trace is a set of active IDs, so rapid repeats can merge.
        return {t for t in ticks if ticks.isdisjoint(range(t-4, t))}

    for cue in a:
        if starts(a[cue]) != starts(b[cue]):
            raise ValueError(f'{cue:x} onset groups differ')
    return len(a), sum(len(a[k] ^ b[k]) for k in a)


def attacks(paths, ffmpeg):
    from check_stereo_output import audio, np, RATE, correlation

    def bursts(path):
        samples = audio(path, ffmpeg)
        active = np.flatnonzero(samples.any(axis=1))
        for x in np.split(active, np.flatnonzero(np.diff(active) > RATE*.06)+1):
            if len(x) and x[0] > RATE*30:
                yield samples[x[0]:x[-1]+1].astype(float)

    for room, town in zip(*(bursts(path) for path in paths), strict=True):
        n = min(2500, len(room), len(town))
        x, y = room[:n], town[:n]
        gain = (x*y).sum(axis=0)/(x*x).sum(axis=0)
        score = correlation(x, y)
        if n < 100 or not np.isfinite([score, gain]).all() or min(score) < .99 or max(abs(gain-1)) > .01:
            raise ValueError(f'Inconclusive attack {n} {score}')
        yield min(score), min(gain), max(gain)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Also compare isolated cue attacks')
    args = parser.parse_args()
    for batch in (5944, 5951):
        for i, pair in enumerate(('AU', 'BV', 'CY', 'DZ')):
            run = batch
            rows, paths = zip(*(capture(args.root, run, lab, ITEMS[i]) for lab in pair))
            count, delta = check(*rows)
            print(f'R{run} {pair} {count} cues, {delta} differing active polls')
            if args.ffmpeg:
                scores, low, high = zip(*attacks(paths, args.ffmpeg))
                print(f'{len(scores)} attacks, minimum correlation {min(scores):.4f}, '
                      f'gain {min(low):.4f} to {max(high):.4f}')


if __name__ == '__main__':
    main()
