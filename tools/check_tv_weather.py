"""Compare EUR WA news and weather across the 20 saved floor televisions."""
import argparse
import csv
from pathlib import Path
import subprocess

import numpy as np

from check_saved_tv import capture
from check_tv_schedule import check_pair
from compare_football import wave
from compare_pcm import RATE
from compare_receiver_audio import match
from sound import verify

WIDE = {0x2a5f, 0x2a75, 0x2a82, 0x2c1c, 0x2d31, 0x2df7, 0x304d, 0x3064}


def forecast(rows):
    weather = [r for r in rows[200:5100] if r[11] >> 8 == 255]
    if len(weather) < 1803:
        raise ValueError('Short weather cycle')
    songs = song_changes(weather)
    return weather[0][1]/30, songs[0][1]


def song_changes(weather):
    # The report follows a three-cycle pattern independently of the music.
    # Both counters advance at frame 599, two updates before frame zero.
    songs = []
    for i, r in enumerate(weather):
        cycles = (i+2)//601
        song = r[44] >> 16 & 255
        if (r[45] != 3 or song > 2 or r[10] != i % 601 or
                r[44] != (cycles % 3 << 24 | song << 16 | cycles % 7 << 8)):
            raise ValueError(f'Weather state at {i}')
        if not songs or songs[-1][1] != song:
            if i and i != len(songs)*7*601-2:
                raise ValueError(f'Unexpected song change at {i}')
            songs.append((i, song))
        if len(songs) != cycles//7+1:
            raise ValueError(f'Missed song change at {i}')
    return songs


def voices(data):
    # The four weather voice banks each use five consecutive samples.
    # Check the first wave of each phrase, in playback order.
    verify(data)
    for index in (0, 5, 10, 15):
        x, rate = wave(data, index, archive=0x115b6e0)
        yield np.interp(np.arange(0, len(x)-1, rate/RATE), np.arange(len(x)), x)[:, None]


def recording(root, ffmpeg, run, lab, start):
    movie = root/f'azdense{lab}/turn{run}.mkv'
    cmd = [ffmpeg, '-loglevel', 'error', '-ss', str(start+6), '-i', str(movie),
           '-vn', '-t', '63', '-ar', str(RATE), '-ac', '1', '-f', 's16le', 'pipe:1']
    raw = subprocess.check_output(cmd)
    y = np.frombuffer(raw, '<i2').reshape(-1, 1)
    if len(y) < 62*RATE:
        raise ValueError('Short recording')
    return y


def reports(audio, refs):
    scores = []
    for ref, when in zip(refs, (.5, 6.5, 20.5, 27.5), strict=True):
        score, stamp = match(ref, audio, when+3.25, 2.5)
        control, _ = match(ref, audio, 47+len(scores)*3, 1.5)
        scores.append((score, control, stamp-when))
    return np.array(scores)


def music(y, samples, delay):
    # The third report cycle has no presenter. Compare its backing track
    # against all three indoor choices, aligned from the first voice.
    scores = []
    for ref, start in samples:
        scores.append(np.median([match(ref[i*RATE:(i+1)*RATE], y, i+delay-start, .8)[0]
                                 for i in (47, 49, 51, 53, 55, 57, 59)]))
    return np.array(scores)


def check(root, ffmpeg=None, archive=None):
    refs = list(voices(archive)) if ffmpeg else []
    samples = {}
    with (Path(__file__).resolve().parents[1]/'docs/receivers.csv').open(newline='') as source:
        models = [int(row['item'], 16) for row in csv.DictReader(source) if row['kind'] == '41']
    if len(set(models)) != 20 or len(models) != 20:
        raise ValueError('Expected 20 distinct floor TVs')
    for batch in range(5610, 5615):
        pending = []
        for i, (house, town) in enumerate(zip('ABCD', 'UVYZ')):
            model = models[(batch-5610)*4+i]
            # Wisp started dialogue in R5614 Y. Use a fresh pair for 304D.
            run = 5619 if model == 0x304d else batch
            centre = 16 if model in WIDE else 0
            rows = [capture(root, run, lab, -40, model=model, centre=centre) for lab in (house, town)]
            counts = check_pair(*rows, (2, 255), True, channel=13 if model == 0x2ea2 else 12)
            if min(counts.values()) < 1000:
                raise ValueError(f'Insufficient overlap for {model:04X}')
            result = [f'{model:04X}', run, house+town, counts[2], counts[255]]
            for lab, data in zip((house, town), rows):
                start, song = forecast(data)
                if not ffmpeg:
                    continue
                y = recording(root, ffmpeg, run, lab, start)
                q = reports(y, refs)
                if (not np.isfinite(q).all() or min(q[:, 0]) < .2 or
                        min(q[:, 0]-q[:, 1]) < .1 or np.ptp(q[:, 2]) > .45):
                    raise ValueError(f'Unconfirmed weather voice {run}{lab} {q}')
                result.extend([song, f'{min(q[:, 0]):.3f}', f'{max(q[:, 1]):.3f}'])
                if run == 5610 and lab in 'ACD':
                    samples[song] = (y, q[0, 2])
                if lab == town:
                    pending.append((result, y, q[0, 2], song))
            if not ffmpeg:
                yield result
        if ffmpeg:
            if set(samples) != {0, 1, 2}:
                raise ValueError('Missing indoor song reference')
            for result, y, delay, song in pending:
                scores = music(y, [samples[i] for i in range(3)], delay)
                gap = scores[song]-np.delete(scores, song).max()
                if not np.isfinite(gap) or gap < .05 or scores[song] < .2:
                    raise ValueError(f'Weather music mismatch {result[0]} {scores}')
                yield result+[f'{x:.3f}' for x in scores]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    if bool(args.ffmpeg) != bool(args.archive):
        parser.error('Use --archive and --ffmpeg together for audio verification')
    header = ['item', 'run', 'profiles', 'news', 'weather']
    if args.ffmpeg:
        for place in ('room', 'town'):
            header.extend(f'{place} {k}' for k in ('song', 'voice min', 'control max'))
        header.extend(['swing', 'love song', 'Paris'])
    print(*header, sep=',')
    for result in check(args.root, args.ffmpeg, args.archive.read_bytes() if args.archive else None):
        print(*result, sep=',', flush=True)
