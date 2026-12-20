"""Compare table model routing with a 760 KiB primary under TV programme pressure."""
import argparse
from pathlib import Path

from check_mixed_registry import ROW
from check_mixed_tables import read_tables, visibility
from check_table_fallbacks import phase


def trial(root, run, label):
    bits = 'ABCDUVYZ'.index(label) % 4
    secondary, pressure = (204, 180) if run % 4 else (208, 176)
    rows, links, walk, seen = read_tables(root, run, bits, label, 760, secondary, pressure)
    if not links or seen != 48:
        raise ValueError(f'R{run} {label} missing attachment or coverage')
    if any(r[44] != 1177052 or r[54] != 398812 or r[50] < 96*1024 for r in rows[110:]):
        raise ValueError(f'R{run} {label} reserve changed')
    first = next(r[3] for r in rows if r[28])
    if (not first or rows[first-1][50] != 396448 + (148-pressure)*1024
            or rows[first][50] < 128*1024):
        raise ValueError(f'R{run} {label} wrong stage load')
    if run >= 3760 and any(r[61] or r[62] for r in rows):
        raise ValueError(f'R{run} {label} unexpected obstruction')
    if run in (3788, 3790) and first != (84 if bits % 2 else 88):
        raise ValueError(f'R{run} {label} unexpected opening time')
    result = phase(rows[110:420]), phase(rows[420:710]), walk
    print(run, label, first, *result)
    return result


def interrupted(root, label):
    # Rows flush in batches of 20. A missing marker does not rule out
    # an intervention in the final unflushed block.
    path = root/f'azdense{label}/user/sdmc/Vapecord/Pa3774.bin'
    trace = list(ROW.iter_unpack(path.read_bytes()))
    with (root/f'wall3774{label}.log').open('rb') as f:
        first = next(line for line in f if b'unmapped' in line.lower())
    pc = b'0x00614A68' if label == 'U' else b'0x006F7A60'
    if (len(trace) != 1580 or any(r[3] != 0xffffffff for r in trace)
            or pc not in first):
        raise ValueError(f'R3774 {label} unexpected start failure')
    for run in (3786, 3790):
        path = root/f'azdense{label}/user/sdmc/Vapecord/Pa{run}.bin'
        rows = list(ROW.iter_unpack(path.read_bytes()))
        first_input = next(r[1] for r in rows if r[3] == 0)
        first_slot = next(r[1] for r in rows if r[3] != 0xffffffff and r[12])
        if (first_input, first_slot) != (1598, 1601):
            raise ValueError(f'R{run} {label} changed comparison window')


def main(root, ffmpeg):
    baseline = {}
    for run in (3052, 3054, 3760, 3762):
        for label in ('UVYZ' if run % 4 else 'ABCD'):
            result = trial(root, run, label)
            if run < 3760:
                baseline[label] = result
    for base in (3764, 3772):
        for offset, pair in enumerate(('AB', 'UV', 'CD', 'YZ')):
            for label in pair:
                run = base+2*offset
                if run == 3774:
                    interrupted(root, label)
                else:
                    trial(root, run, label)
    for run in (3784, 3786, 3788, 3790):
        for label in ('UVYZ' if run % 4 else 'ABCD'):
            result = trial(root, run, label)
            if run < 3788:
                if result != baseline[label]:
                    raise ValueError(f'R{run} {label} did not reproduce the original drops')
                continue
            if result != ((31, 0, 0), (31, 0, 0), (31, 10, 0, 0, 0)):
                raise ValueError(f'R{run} {label} recovery regression')
            if ffmpeg and label in 'ACUY':
                visibility(root, run, label, ffmpeg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--ffmpeg')
    args = parser.parse_args()
    main(args.root, args.ffmpeg)
