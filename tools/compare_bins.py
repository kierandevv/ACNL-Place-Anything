"""Check EUR Welcome amiibo disposal taps, cancellations and pocket transfers."""
import argparse
from pathlib import Path
from struct import pack, unpack

from compare_display import ROW

EMPTY = 0x7ffe
BINS = (0x2bf5, 0x2bf6, 0x2bf7, 0x2bf8, 0x2f76, 0x2f98, 0x2fb9, 0x30b0)
HOLDS = (1, 2, 3, 4, 5, 6, 8, 9, 12, 16, 17, 18)


def read(path, items, length):
    rows = list(ROW.iter_unpack(path.read_bytes()))
    if len(rows) != len(items)*length:
        raise ValueError(f'Wrong length in {path}')
    for i, item in enumerate(items):
        trial = rows[i*length:(i+1)*length]
        if any(r[0] != item or r[1] != t for t, r in enumerate(trial)):
            raise ValueError(f'Wrong model or update in {path}')
        yield trial


def compare(house, town):
    tails = []
    for a, b in zip(house[276:], town[276:], strict=True):
        for j in (0, 1, 2, 3, 7, 8, 12, 15):
            if a[j] != b[j]:
                raise ValueError(f'{a[0]:04X} field {j} at {a[1]}')
        # The outdoor motion wrapper plays the same clip under action 196.
        if (196 if a[14] in (98, 99, 67) else a[14]) != b[14]:
            raise ValueError(f'Action at {a[1]}')
        t = a[1]
        # A native handle can disappear on a different audio update.
        # Compare every onset and report release offsets independently.
        left = a[9] if a[9] != house[t-1][9] else 0
        right = b[9] if b[9] != town[t-1][9] else 0
        if left != right:
            raise ValueError(f'Cue at {t}')
        if a[9] != b[9]:
            tails.append((f'{a[0]:04X}', t, a[9], b[9]))
    return tails


def taps(rows):
    item = rows[0][0]
    for k, hold in enumerate(HOLDS):
        start = 280 + 192*k
        reach = max(hold, 2)
        for i, r in enumerate(rows[start:start+180]):
            if bool(r[7] & 1) != (i < hold):
                raise ValueError(f'Wrong hold at {r[1]}')
            menu = hold < 18 and reach+4 <= i < 116
            lid = hold < 18 and reach+1 <= i < 116
            if r[3] != (42 if menu else 0) or r[8] != int(lid) or r[2] != EMPTY:
                raise ValueError(f'Wrong menu, lid or pocket at {r[1]}')
            if i == reach+3 and r[9] != (0x1000463 if hold < 18 else 0):
                raise ValueError(f'Opening sound at {r[1]}')
        if rows[start+170][13] != 2 or rows[start+170][14] != 6:
            raise ValueError(f'Map or player stuck after hold {hold}')
    if rows[2601][2] != item or rows[-1][14] != 6:
        raise ValueError('Pickup failed')


def disposal(rows, full):
    item = rows[0][0]
    compact = item in (0x2bf8, 0x2f76)
    digest = rows[260][6]
    for r in rows[260:]:
        t = r[1]
        menu = 289 <= t < 442 or (not compact and 529 <= t < 629)
        if r[3] != (42 if menu else 0):
            raise ValueError(f'Picker at {t}')
        if 431 <= t < 442 and (r[10] != 0xc000 or r[11] != 1):
            raise ValueError(f'Confirmation at {t}')
        if menu and not (431 <= t < 442) and r[10]:
            raise ValueError(f'Stale selection at {t}')
        slot12 = 0x2c46 if full else item if t >= 701 else EMPTY
        slot14 = 0x2bc7 if t < 442 else item if full and t >= 701 else EMPTY
        slot15 = 0x29e0 if t < 442 else EMPTY
        if (r[2], r[4], r[5], r[6]) != (slot12, slot14, slot15, digest):
            raise ValueError(f'Pocket mutation at {t}')
    if rows[-1][14] != 6 or rows[-1][13] != 2:
        raise ValueError('Did not recover after pickup')


def changed(rows, appearance):
    """An edit between confirmation and removal must invalidate the entire mask."""
    for r in rows[260:]:
        t = r[1]
        if 431 <= t < 442 and (r[10] != 0xc000 or r[11] != 1):
            raise ValueError(f'No confirmed selection at {t}')
        expected = 0x2c46 if not appearance and t >= 435 else 0x2bc7
        flag = int(appearance and 435 <= t < 507)
        if (r[4], r[5], r[6]) != (expected, 0x29e0, flag):
            raise ValueError(f'Stale disposal at {t}')
        if r[2] != (r[0] if t >= 701 else EMPTY):
            raise ValueError(f'Failed pickup at {t}')
    if rows[-1][14] != 6 or rows[-1][13] != 2:
        raise ValueError('Failed to recover after stale selection')


def movement(house, town):
    def depth(row, j):
        return unpack('<f', pack('<I', row[j]))[0]

    for rows in (house, town):
        for tick, delta, yaw in ((400, -32, 0), (560, 0, 0), (720, 0, 49152), (880, 0, 0)):
            if (depth(rows[tick], 5)-depth(rows[270], 5) != delta
                    or depth(rows[tick], 6)-depth(rows[270], 6) != delta
                    or rows[tick][8] != yaw or rows[tick][13] != 2):
                raise ValueError(f'Failed movement or map return at {tick}')
        if rows[0][0] in BINS and rows[919][3] != 42:
            raise ValueError('Failed to open bin after movement')
        if rows[-1][2] != rows[0][0] or rows[-1][14] != 6:
            raise ValueError('Failed pickup after movement')
    for a, b in zip(house[260:], town[260:], strict=True):
        t = a[1]
        if (a[7] != b[7] or a[12] != b[12] or (a[14] == 6) != (b[14] == 6)
                or a[3] != b[3] or (t < 910 and a[3])):
            raise ValueError(f'{a[0]:04X} movement or release at {t}')
        if t < 900 and a[8] != b[8]:
            raise ValueError(f'Rotation at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D Vapecord folders')
    parser.add_argument('--timing-only', action='store_true',
                        help='Report native cue lifetime differences without failing on them')
    args = parser.parse_args()
    differences = []
    a, b, c, d = args.profiles
    for run in (879, 880, 881):
        tails = []
        for index, pair in enumerate(((b, d), (a, c))):
            items = (BINS[3*index],) if run == 881 else BINS[index::2]
            length = 2720 if run == 881 else 800
            trials = [read(folder/f'Pa{run}.bin', items, length) for folder in pair]
            for house, town in zip(*trials, strict=True):
                for rows in (house, town):
                    if run == 881:
                        taps(rows)
                    else:
                        disposal(rows, run == 879)
                tails += compare(house, town)
        print(f'R{run} timings matched. Live cue differences (item, update, house, town) {tails}')
        differences.extend(tails)
    controls = ((0x2bf5, 0x2bf8), (0x2c46, 0x29e0), (0x2bc7, 0x2f28))
    for run, items in enumerate(controls, 882):
        for item, pair in zip(items, ((b, d), (a, c))):
            movement(*(next(read(folder/f'Pa{run}.bin', (item,), 1300)) for folder in pair))
        print(f'R{run} matched slide, turn and release timing')
    for index, folder in enumerate((b, a, d, c)):
        for rows in read(folder/'Pa885.bin', BINS[index % 2::2], 800):
            changed(rows, index >= 2)
    print('R885 preserved both pockets on all 16 stale selections')
    if differences and not args.timing_only:
        raise SystemExit(f'Native cue lifetime differed on {len(differences)} samples')


if __name__ == '__main__':
    main()
