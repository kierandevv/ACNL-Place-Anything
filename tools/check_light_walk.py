"""Measure saved switch combinations in matched private vertical recordings."""
import argparse
from pathlib import Path

from check_cluster_walk import PREFIX, layout_files, pos, verify_recovery
from check_screen_turns import marked_frames
from check_tall_walk import capture, seal
from check_vertical_walk import crossings, read_trace


def dark(folder, index):
    data = (folder/'garden_plus.dat').read_bytes()
    files = layout_files(folder)
    for slot in (0, 1):
        name = f'{PREFIX}-{slot}.bin'
        buf = bytearray(files[name])
        offset = 18 + 10*index
        if buf[offset] & 12 != 8:
            raise ValueError('Expected saved powered lamp or sign')
        buf[offset] ^= 12
        files[name] = buf
    return seal(data, files)


def control(root, town, run, index, source):
    data, files = dark(root/f'{source}{town}', index)
    records = verify_recovery(root, run, town, root/f'dark{run}{town}', data, files)
    return records, read_trace(root, run, town)


def samples(path, ffmpeg, targets):
    # Fixed screen crops for the shade, sign face and player at Z 1360.
    result = {}
    for t, frame in marked_frames(path, ffmpeg, targets):
        result[t] = tuple(float(region.mean()) for region in (
            frame[38:100, 235:280], frame[108:158, 240:283],
            frame[65:126, 182:222, 0], frame[65:126, 182:222, 2]))
    return result


def verify(root, town, ffmpeg):
    # Two independent switches. Use both-on as the moving reference.
    original, before = capture(root, 2759, town)
    runs = [(2759, original, before),
            (2763, *control(root, town, 2763, 46, 'tall2757')),
            (2764, *control(root, town, 2764, 47, 'tall2757')),
            (2765, *control(root, town, 2765, 47, 'dark2763'))]
    targets = [min(range(i+70, i+310), key=lambda t: abs(pos(before[t])[1]-1360))
               for i in range(0, 4200, 420)]
    for run, records, play in runs:
        crossings(root, run, town, (records, play))
        if any(pos(a) != pos(b) or a[6] != b[6] or a[8:14] != b[8:14]
               for a, b in zip(before, play, strict=True)):
            raise ValueError(f'Unmatched path or actor set {town} {run}')
        if any(play[t][11] & 0xc000 != 0xc000 for t in targets):
            raise ValueError(f'Missing device {town} {run}')
    if not ffmpeg:
        return
    views = [samples(root/f'azdense{town}/turn{run}.mkv', ffmpeg, targets)
             for run, _, _ in runs]

    shade, face, red, blue = [], [], [], []
    for t in targets:
        both, sign, lamp, off = (view[t] for view in views)
        shade.extend((both[0]-sign[0], lamp[0]-off[0]))
        face.extend((both[1]-lamp[1], sign[1]-off[1]))
        red.append(both[2]-off[2])
        blue.append(both[3]-off[3])
    for name, values in [('shade', shade), ('sign', face), ('player red', red), ('player blue', blue)]:
        print(town, name, 'min/mean/max', *(round(x, 2) for x in
              (min(values), sum(values)/len(values), max(values))))
    if min(shade) < 5 or min(face) < 2:
        raise ValueError('Missing individual switch response')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg', help='Decode the private screen recordings')
    args = parser.parse_args()
    for town in 'AD':
        verify(args.root, town, args.ffmpeg)
