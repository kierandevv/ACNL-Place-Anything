"""Check two native music changes during one continuous weather programme."""
import argparse
from pathlib import Path

import numpy as np

from check_saved_tv import capture
from check_tv_schedule import check_pair
from check_tv_weather import forecast, recording, reports, song_changes, voices
from compare_pcm import RATE
from compare_receiver_audio import match


def references(root, ffmpeg, refs, *, outside):
    # Always compare across locations to avoid matching the room ambience.
    sources = ([(5610, 'V', 0x2a6c, 0), (5610, 'U', 0x2a5f, 16), (5611, 'V', 0x2aba, 0)]
               if outside else
               [(5610, 'A', 0x2a5f, 16), (5610, 'C', 0x2a75, 16), (5610, 'D', 0x2a82, 16)])
    samples = {}
    for run, lab, model, centre in sources:
        rows = capture(root, run, lab, -40, model=model, centre=centre)
        start, song = forecast(rows)
        audio = recording(root, ffmpeg, run, lab, start)
        samples[song] = audio, reports(audio, refs)[0, 2]
    return [samples[i] for i in range(3)]


def identify(audio, delay, samples):
    scores = []
    for ref, start in samples:
        # Different tracks can share a loud sound for several seconds.
        # Require the same delay across the song, within two samples.
        matches = []
        for i in range(14, 24):
            score, stamp = match(ref[i*RATE:(i+1)*RATE], audio, i+delay-start, 1)
            matches.append((score, round((stamp-i)*RATE)))
        scores.append(max(sum(s for s, t in matches if abs(t-lag) <= 2)
                          for _, lag in matches)/len(matches))
    return np.array(scores)


def check_audio(root, ffmpeg, lab, weather, changes, refs, samples):
    for k, (i, song) in enumerate(changes):
        audio = recording(root, ffmpeg, 5624, lab, weather[i][1]/30)
        # Report phase 2 is silent. Use the following report to align it.
        when, voice = ((.5, 0), (.5, 2), (20.5, 0))[k]
        score, stamp = match(refs[voice], audio, when+3.5, 3)
        scores = identify(audio, stamp-when, samples)
        gap = scores[song]-np.delete(scores, song).max()
        print(lab, i, song, round(score, 3), scores.round(3))
        if not np.isfinite(score+gap) or score < .2 or gap < .05 or scores[song] < .2:
            raise ValueError(f'Unconfirmed music or voice {lab} at {i}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    if bool(args.ffmpeg) != bool(args.archive):
        parser.error('Pass both --ffmpeg and --archive for sound checks')
    if args.ffmpeg:
        refs = list(voices(args.archive.read_bytes()))
        samples = [references(args.root, args.ffmpeg, refs, outside=x) for x in (True, False)]
    for model, pair, centre, channel in ((0x2ea2, 'AU', 0, 13), (0x2f28, 'BV', 0, 12),
                                         (0x3064, 'DZ', 16, 12)):
        rows = [capture(args.root, 5624, lab, -40, model=model, centre=centre, extended=True)
                for lab in pair]
        counts = check_pair(*rows, (2, 255), True, channel=channel, end=None)
        print(f'{model:04X}', counts)
        if counts[255] < 18*601:
            raise ValueError('Incomplete extended forecast')
        for index, (lab, data) in enumerate(zip(pair, rows)):
            weather = [r for r in data[200:] if r[11] >> 8 == 255]
            changes = song_changes(weather)
            if len(changes) != 3:
                raise ValueError(f'Expected two song changes in {lab}')
            print(lab, changes)
            if args.ffmpeg:
                check_audio(args.root, args.ffmpeg, lab, weather, changes, refs, samples[index])


if __name__ == '__main__':
    main()
