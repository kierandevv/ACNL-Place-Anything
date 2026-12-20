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


def mixed_attacks(reference, recording, ffmpeg):
    """Find the isolated selector signatures with the music and ambience left on."""
    from check_stereo_output import audio, np, RATE, align, correlation

    isolated = audio(reference, ffmpeg)
    mix = audio(recording, ffmpeg)
    previous = last = None
    for start, end in burst_ranges(isolated):
        x = isolated[start:min(start+(12000 if previous is None else 2500), end)].astype(float)
        if previous is None:
            # Opening and Play share an attack. Search only the opening window.
            lo = RATE*60
            pos = lo+align(x, mix[lo:RATE*89])
        else:
            spacing = start-last
            lo = max(previous+1, previous+spacing//2)
            hi = previous+int(spacing*1.4+RATE*.13)
            # Match sharp transients even under a sustained note. Both channels
            # must then agree at the same sample using the unfiltered waveform.
            a = np.diff(x.mean(axis=1))
            b = np.diff(mix[lo:hi].mean(axis=1))
            if len(b) < len(a):
                raise ValueError('Incomplete mixed audio window')
            size = 1 << (len(b)-1).bit_length()
            product = np.fft.rfft(b, size)*np.fft.rfft(a, size).conj()
            pos = lo+int(np.fft.irfft(product, size)[:len(b)-len(a)+1].argmax())
        previous, last = pos, start
        y = mix[pos:pos+len(x)].astype(float)
        score = correlation(x, y)
        gain = (x*y).sum(axis=0)/(x*x).sum(axis=0)
        if not np.isfinite([score, gain]).all():
            raise ValueError('Invalid mixed attack')
        # Remove slow background variation at the already chosen offset.
        # Nearby samples are negative controls, never alignment candidates.
        dx, dy = np.diff(x, n=2, axis=0), np.diff(y, n=2, axis=0)
        sharp = min(correlation(dx, dy))
        scale = (dx*dy).sum(axis=0)/(dx*dx).sum(axis=0)
        if pos < 200 or pos+len(x)+200 > len(mix):
            raise ValueError('Missing control window')
        control = max(min(correlation(dx, np.diff(
            mix[pos+d:pos+d+len(x)].astype(float), n=2, axis=0)))
            for d in (-200, -91, -45, 45, 91, 200))
        if not (sharp >= .65 and sharp > control+.1 and max(abs(scale-1)) <= .1):
            raise ValueError(f'Inconclusive transient at {pos}, {sharp=} {scale=} {control=}')
        yield min(score), min(gain), max(gain), sharp, control


def burst_ranges(samples):
    from check_stereo_output import np, RATE

    active = np.flatnonzero(samples.any(axis=1))
    for x in np.split(active, np.flatnonzero(np.diff(active) > RATE*.06)+1):
        if len(x) and x[0] > RATE*30:
            yield int(x[0]), int(x[-1])+1


def attacks(paths, ffmpeg):
    from check_stereo_output import audio, np, correlation

    def bursts(path):
        samples = audio(path, ffmpeg)
        for start, end in burst_ranges(samples):
            yield samples[start:end].astype(float)

    for room, town in zip(*(bursts(path) for path in paths), strict=True):
        n = min(2500, len(room), len(town))
        x, y = room[:n], town[:n]
        gain = (x*y).sum(axis=0)/(x*x).sum(axis=0)
        score = correlation(x, y)
        if n < 100 or not np.isfinite([score, gain]).all() or min(score) < .99 or max(abs(gain-1)) > .01:
            raise ValueError(f'Inconclusive attack {n} {score}')
        yield min(score), min(gain), max(gain), np.array_equal(room, town)


def transfer(rows, case):
    """Check the complete observed pocket and library interval, including cancellation."""
    for t in range(301, 1300):
        r = rows[t]
        if case == 0 and r[59] != 16:
            raise ValueError(f'Full pocket unexpectedly free at {t}')
        consumed = case == 2 and t >= 726
        item = (0x2a4b, 0x212b, 0x2136, 0x2bc7)[case]
        if r[57] != (0x7ffe if consumed else item) or r[58] != (0x87f if consumed else 0x7f):
            raise ValueError(f'Unexpected song transfer at {t}')
    cues = levels(rows)
    expected = (
        ((563, 0x3c1), (716, 0x38e), (833, 0x3c1), (961, 0x398), (966, 0x38e)),
        ((706, 0x4f8), (728, 0x3c1), (941, 0x38e), (1061, 0x392)),
        ((706, 0x4f8), (1061, 0x392)),
        ((431, 0x4fa), (606, 0x4fa), (766, 0x4fa), (921, 0x4fa)),
    )
    for t, cue in expected[case]:
        if t not in cues.get(cue, set()):
            raise ValueError(f'Missing {cue:x} at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Also compare isolated cue attacks')
    args = parser.parse_args()
    for i, (run, pair) in enumerate(((5972, 'AU'), (5986, 'BV'), (6000, 'CY'), (5972, 'DZ'))):
        rows = [capture(args.root, run, lab, ITEMS[i])[0] for lab in pair]
        for trace in rows:
            transfer(trace, i)
        count, delta = check(*rows)
        print(f'R{run} {pair} transfer checks, {count} cues, {delta} differing active polls')
    for run in (5944, 5951):
        for i, pair in enumerate(('AU', 'BV', 'CY', 'DZ')):
            rows, paths = zip(*(capture(args.root, run, lab, ITEMS[i]) for lab in pair))
            count, delta = check(*rows)
            print(f'R{run} {pair} {count} cues, {delta} differing active polls')
            if run == 5944:
                full = 6014 if pair == 'BV' else 5958
                other, movies = zip(*(capture(args.root, full, lab, ITEMS[i]) for lab in pair))
                check(*other)
                for lab, ref, normal, path, movie in zip(pair, rows, other, paths, movies):
                    check(ref, normal)
                    if args.ffmpeg:
                        mixed = list(mixed_attacks(path, movie, args.ffmpeg))
                        if len(mixed) != (10, 10, 8, 10)[i]:
                            raise ValueError('Unexpected isolated burst count')
                        strong = sum(c >= .5 and lo >= .85 and hi <= 1.15 for c, lo, hi, _, _ in mixed)
                        print(f'R{full}{lab} raw {strong}/{len(mixed)}, '
                              f'transient min {min(x[3] for x in mixed):.4f}, '
                              f'control max {max(x[4] for x in mixed):.4f}')
            if args.ffmpeg:
                scores, low, high, identical = zip(*attacks(paths, args.ffmpeg))
                print(f'{len(scores)} attacks, minimum correlation {min(scores):.4f}, '
                      f'gain {min(low):.4f} to {max(high):.4f}, {sum(identical)} identical bursts')


if __name__ == '__main__':
    main()
