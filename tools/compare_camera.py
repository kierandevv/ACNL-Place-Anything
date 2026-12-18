"""Verify private EUR WA L+R captures across cold starts and room returns."""
import argparse
from pathlib import Path

from PIL import Image

from compare_eject import read


def scene(rows, room, extra=True):
    expected = 0x203 if room or extra else 1
    for row in rows:
        if row[15] != room or row[3] != expected or row[14] & 15 != (0 if room else 15):
            raise ValueError(f'Wrong room or animation bank at {row[1]}')
        if row[5] != (0 if room else 0xffffffff):
            raise ValueError(f'Wrong active actor mask at {row[1]}')
        if not row[12] or not row[13] or (row[12] != row[13]) != bool(extra or room):
            raise ValueError(f'Unexpected turn clip addresses at {row[1]}')
    return {row[6] for row in rows}


def images(sd, first, count):
    sizes = []
    for number in range(first, first+count):
        file, = (sd/'DCIM').rglob(f'HNI_{number:04d}.JPG')
        with Image.open(file) as image:
            image.load()
            if image.format != 'JPEG' or image.size != (400, 240):
                raise ValueError(f'Unexpected capture format in {file}')
            lo, hi = image.convert('L').getextrema()
            if hi - lo < 40:
                raise ValueError(f'Low contrast capture in {file}')
        sizes.append(file.stat().st_size)
    return min(sizes), max(sizes)


def check(folder, extra):
    run = 1408 if extra else 1409
    cold = read(folder/f'Pa{run}.bin', 1800)
    if scene(cold[300:], 0, extra) != {0x42588 if extra else 0x8b588}:
        raise ValueError(f'R{run} photo heap')
    if cold[1400][4] != 26:
        raise ValueError(f'R{run} pocket control')
    visits = read(folder/'Pa1410.bin', 4900)
    for index in range(7):
        room = 3 if index % 2 else 0
        rows = visits[index*700:(index+1)*700]
        for t, row in enumerate(rows):
            if row[2] != (768 if 280 <= t < 325 or 480 <= t < 525 else 0):
                raise ValueError(f'R1410 button sequence at {row[1]}')
        if scene(rows[200:], room) != {0x8b588 if room else 0x42588}:
            raise ValueError(f'R1410 heap on visit {index}')
    low, high = images(folder.parent, 16, 17)
    print(f'R{run} and R1410, 17 JPEGs, {low}–{high} bytes, three room returns')


def taps(folder, profile):
    extra = profile <= 2
    for run in (1411, 1412, 1413):
        rows = read(folder/f'Pa{run}.bin', 2900)
        if scene(rows[300:], 0, extra) != {0x42588 if extra else 0x8b588}:
            raise ValueError(f'R{run} photo heap')
        lengths = ([1, 3, 5, 6, 8, 10, 12, 16, 20, 30] if run == 1411
                   else [5 + (profile + run - 1412) % 2] * 10)
        for i, length in enumerate(lengths):
            start = 360 + i*240
            if any(row[2] != (768 if offset < length else 0)
                   for offset, row in enumerate(rows[start:start+240])):
                raise ValueError(f'R{run} input duration at {start}')
    # Check the files against the trace completion times so a later run
    # cannot fill in a missing capture from an earlier trial.
    sd = folder.parent
    stamps = [(folder/f'Pa{run}.bin').stat().st_mtime_ns for run in range(1410, 1414)]
    expected = [7, 10 if profile % 2 else 0, 0 if profile % 2 else 10]
    photos = [file.stat().st_mtime_ns for file in (sd/'DCIM').rglob('HNI_*.JPG')]
    counts = [sum(a < t <= b for t in photos) for a, b in zip(stamps, stamps[1:])]
    if counts != expected:
        raise ValueError(f'{folder} photo counts {counts}, expected {expected}')
    images(sd, 33, 17)
    print(f'R1411–13 profile {profile}, photos {counts}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs=4, type=Path, help='A B C D trace directories')
    for i, folder in enumerate(parser.parse_args().folders):
        check(folder, i < 2)
        taps(folder, i+1)


if __name__ == '__main__':
    main()
