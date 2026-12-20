"""Check separated lamp and sign illumination in the private two-point experiment."""
import argparse
from pathlib import Path

from check_lantern_cluster import ROW, marked_frames, point, verify_recovery
from check_paired_lights import ITEMS, PREFIX, fixture, seal


TWINS = (0x04012a28, 0x08022a28)


def separated(root, bits, twins, *, north=False):
    data, files = fixture(root, bits, TWINS if twins else ITEMS)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        layout = bytearray(files[name])
        for k in range(2):
            start = 12+10*(46+k)+4
            layout[start:start+2] = bytes((40, 27+4*k) if north else (39+4*k, 29 if twins else 28))
        files[name] = layout
    return seal(data, files)


def check_pair(row, bits, z):
    if point(row, 5) != (1328, 112, 944) or row[2] or row[46] >> 24 != 22:
        raise ValueError('Pose or clock')
    for k, start in enumerate((10, 20)):
        on = (bits >> k) & 1
        if (not row[start] or point(row, start+1) != (1264+128*k, 112, z)
                or row[start+4:start+7] != (on, on, 2)):
            raise ValueError('Lamp or sign')


def check_source(row, second, power, x, green, z=912, tint=None):
    active, position, color, mask = (51, 57, 60, 53) if second else (32, 33, 38, 55)
    if row[active] != bool(power):
        raise ValueError('Unexpected active source')
    if not power:
        return
    if row[mask] != 11 or point(row, position) != (x, 136, z):
        raise ValueError('Light set or position')
    expected = tint or (.32*power.bit_count(), green, 0)
    if not all(abs(a-b) < 1e-6 for a, b in zip(point(row, color), expected)):
        raise ValueError('Wrong tint')


def check(root, run, lab, bits, ffmpeg):
    import numpy as np

    seed = 'UVYZ'[bits]
    twins = run == 2834
    folder = 'twin2834' if twins else 'dual2826'
    verify_recovery(root, run, lab, root/f'{folder}{seed}', *separated(root, bits, twins), count=2)
    base = root/f'azdense{lab}'
    rows = list(ROW.iter_unpack((base/f'user/sdmc/Vapecord/Pa{run}.bin').read_bytes()))
    samples = {r[3]: r for r in rows if r[3] != 0xffffffff}
    if run in (2829, 2830):
        inside = [r for r in rows if r[2] == 3 and r[29] == 130]
        if len(inside) != 2 or any(r[8] for r in inside):
            raise ValueError('Point instance still present inside or house entry missing')
        ticks = [visit*65536+t for visit in range(3) for t in range(160, 230)]
    else:
        ticks = range(300, 600)
    for t in ticks:
        r = samples[t]
        check_pair(r, bits, 944 if twins else 912)
        if run in (2827, 2830):
            if not r[8] or r[17] or r[18]:
                raise ValueError('Single-point control')
            check_source(r, False, bits, 1392 if bits == 2 else 1264, .16*(bits & 1))
        else:
            if not r[17] or not r[18] or r[17] == r[18] or r[8] != r[18]:
                raise ValueError('Missing second process')
            if any(r[k] != samples[t-1][k]+1 for k in (19, 28)):
                raise ValueError('Update count')
            if twins:
                if (r[27], r[63]) != TWINS:
                    raise ValueError('Remake words')
                check_source(r, False, bits & 1, 1264, 0, 944, (0, .32, 0))
                check_source(r, True, bits & 2, 1392, 0, 944, (.32, 0, .32))
            else:
                check_source(r, False, bits & 1, 1264, .16)
                check_source(r, True, bits & 2, 1392, 0)
    if run in (2829, 2830):
        sizes = [samples[t][29] for t in ticks]
        print(run, lab, 'largest stage blocks', sizes[::70])
        if not all(sizes) or len(set(sizes[70:])) != 1:
            raise ValueError('Stage block changed across returns')
        return
    frames = marked_frames(base/f'turn{run}.mkv', ffmpeg, range(300, 600, 20))
    patches = ((110, 208), (267, 208)) if twins else ((110, 191), (267, 195))
    return np.mean([[frame[y:y+18, x:x+34].mean(axis=(0, 1))
                     for x, y in patches] for _, frame in frames], axis=0)


def main():
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for run in (2829, 2830):
        for bits, lab in enumerate('ABCD'):
            check(args.root, run, lab, bits, args.ffmpeg)
    for run in (2827, 2828, 2834):
        values = np.array([check(args.root, run, lab, bits, args.ffmpeg)
                           for bits, lab in enumerate('ABCD')])
        delta = values-values[0]
        print(run, 'lamp and sign ground RGB changes', delta[1:].round(2))
        if delta[1, 0, 1] < 10 or delta[2, 1, 0] < 20:
            raise ValueError('Insufficient response to single sources')
        if run != 2827 and np.max(abs(delta[3]-delta[1]-delta[2])) > 1:
            raise ValueError('Ground response differs from separate sources')


if __name__ == '__main__':
    main()
