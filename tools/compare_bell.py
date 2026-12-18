"""Check repeated judge's bell attacks and decay in private R1454 Azahar mixes."""
import argparse

import numpy as np

from compare_pcm import RATE, align, read
from compare_eject import read as rows


def strikes(audio, first):
    width = 1600
    mono = audio.mean(axis=1)
    blocks = mono[:len(mono)//width*width].reshape(-1, width)
    strength = np.std(np.diff(blocks), axis=1)
    for i in range(24):
        a = int((first+i*5.16-1)*RATE/width)
        peak = (a + strength[a:a+40].argmax())*width
        yield audio[peak-3200:peak+40000]


def levels(clip, ref):
    pos = align(ref, clip[:12000])
    # Track the shared partial near 1987 Hz through changing background music.
    def partial(start):
        a = pos+start
        data = clip[a:a+5000].mean(axis=1)
        spectrum = np.fft.rfft(data*np.hanning(5000))/1250
        return np.linalg.norm(spectrum[303:305])

    return [partial(s) for s in (900, 21200, 28500)]


def main():
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('local', type=Path)
    root = parser.parse_args().local
    ref = next(strikes(read(root/'a1454U.pcm'), 107))[2400:7400]
    for n in 'UVYZ':
        folder = root/f'azdense{n}/user/sdmc/Vapecord'
        arms = rows(folder/'Arms1454.bin', 4400)
        log = rows(folder/'Pa1454.bin', 4400)
        for t in range(455, 4055, 150):
            cues = [r[8] for r in arms[t:t+150]]
            length = cues.count(0x1000805)
            if (log[t][0] != 0x2b22 or log[t][15] != 1 or log[t+7][4] != 619
                    or log[t][7] != int(n != 'Y') or not 33 <= length <= 35
                    or cues != [0]*6+[0x1000805]*length+[0]*(144-length)):
                raise ValueError(f'{n} at {t} missing bell or unexpected cue duration')
        audio = read(root/f'a1454{n}.pcm')
        mix = np.array([levels(c, ref) for c in strikes(audio, 107 if n in 'UV' else 79)])
        if not np.all((mix[:, 0] > 2400) & (mix[:, 1] > 350) & (mix[:, 2] < 300)):
            raise ValueError(f'{n} unexpected attack or decay')
        print(n, '24 strikes, median partial levels', np.median(mix, axis=0).round(1))


if __name__ == '__main__':
    main()
