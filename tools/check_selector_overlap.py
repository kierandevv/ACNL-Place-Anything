"""Check complete selector sounds and separate repeated or simultaneous cues."""
import argparse
from pathlib import Path

from check_selector_cues import burst_ranges, check
from check_stereo_menu import ITEMS, capture


def separate(mixed, parts):
    """Require a sample-exact sum without gain adjustment or trimming."""
    import numpy as np

    residual = mixed.astype(np.int32)
    offsets = []
    for clip in parts:
        active = np.flatnonzero(residual.any(axis=1))
        if not len(active):
            raise ValueError('Missing selector sound')
        start = int(active[0])
        if start+len(clip) > len(mixed) or (offsets and start <= offsets[-1]):
            raise ValueError(f'Invalid overlap at sample {start}')
        offsets.append(start)
        residual[start:start+len(clip)] -= clip
    if np.any(residual):
        raise ValueError(f'Residual audio after {offsets}, peak {np.abs(residual).max()}')
    return offsets


def main():
    from check_stereo_output import audio, np, RATE

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', required=True)
    args = parser.parse_args()

    def pair(run, labs, expected, isolated=False):
        index = 'ABCD'.index(labs[0])
        traces, paths = zip(*(capture(args.root, run, lab, ITEMS[index]) for lab in labs))
        check(*traces)
        if not isolated:
            revised = 6098 if run == 5944 else 6091
            rows, movie = capture(args.root, revised, labs[1], ITEMS[index])
            check(traces[0], rows)
            paths += (movie,)
        channels = []
        for path in paths:
            samples = audio(path, args.ffmpeg)
            clips = [samples[x:y].copy() for x, y in burst_ranges(samples)]
            if len(clips) != expected:
                raise ValueError(f'Unexpected burst count in {path}')
            channels.append(clips)
        if isolated:
            for room, town in zip(*channels):
                if not np.array_equal(room, town):
                    raise ValueError(f'Isolated sound differs in R{run} {labs}')
        return channels

    def report(name, source, index, parts):
        offsets = [separate(clips[index], parts) for clips in source]
        reference, before, after = offsets
        delta = [max(abs(x-y) for x, y in zip(reference, target)) for target in (before, after)]
        print(f'{name} {offsets}, maximum offset difference '
              f'{1000*delta[0]/RATE:.2f} to {1000*delta[1]/RATE:.2f} ms')

    moves = pair(5944, 'AU', 10)
    click = moves[0][2]
    if not np.array_equal(click, moves[1][2]):
        raise ValueError('Reference clicks differ')
    for i, count in ((3, 2), (4, 2), (6, 5), (8, 5)):
        report(f'Navigation {i}', moves, i, [click]*count)

    # Even profiles isolate the first member of each overlapping pair.
    # Odd profiles isolate the second. All playback scheduling stays live.
    primary = pair(6028, 'CY', 5, True)[0]
    reply = pair(6028, 'DZ', 4, True)[0]
    dialog = pair(5944, 'DZ', 10)
    report('Eject question', dialog, 4, [primary[1], reply[0]])
    report('Cancel', dialog, 5, [primary[2], reply[1]])
    report('Empty warning', dialog, 7, [primary[3], reply[2]])

    primary = pair(6035, 'AU', 2, True)[0]
    reply = pair(6035, 'BV', 6, True)[0]
    guide = pair(5951, 'CY', 10)
    report('Guide', guide, 0, [primary[0], reply[0]])
    report('Post-guide eject', guide, 7, [primary[1], reply[3]])

    primary = pair(6035, 'CY', 4, True)[0]
    reply = pair(6049, 'DZ', 3, True)[0]
    removal = pair(5951, 'DZ', 9)
    report('Removal question', removal, 4, [primary[1], reply[0]])
    report('Confirm', removal, 5, [primary[2], reply[1]])


if __name__ == '__main__':
    main()
