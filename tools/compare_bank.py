"""Compare Bellpoint transfers and audit saves on isolated EUR WA profiles."""
import argparse
from pathlib import Path
import struct

from compare_bins import EMPTY
from compare_eject import read
from service_saves import snapshots

MODELS = (0x2ca4, 0x2eca)
WALLET = 63658
LIMIT = 999999999


def balance(row, wallet, bank):
    if (row[4], row[5], row[11]) != (wallet, bank, 98000):
        raise ValueError(f'Balance or loan change at {row[1]}')


def cold(rows, item, run):
    final = run >= 924
    exchange = final and item == MODELS[1]
    step = run - (924 if final else 899)
    saving = (2000 if exchange else 1560, 2000, 1560, None)[step]
    for row in rows[240:saving]:
        t = row[1]
        credited = step > 0 or t >= (1465 if exchange else 1325)
        withdrawn = step > 1 or (step == 1 and t >= 1325)
        credit = (9000 if exchange else 123) if credited else 0
        debit = (9000 if exchange else 123) if withdrawn else 0
        balance(row, WALLET + debit - (0 if exchange else credit), credit-debit)
        if final and row[12] != (11 if exchange and credited else 14):
            raise ValueError(f'Unexpected coupons at {t}')
        displayed = (step == 0 and t >= 483) or step == 1 or (step == 2 and t < 741)
        initial = 0x2bf5 if item == MODELS[0] else 0x2bf8
        pocket = initial if not final and step == 0 and t < 330 else EMPTY if displayed else item
        reservation = (1, 159, item) if displayed else (0, 999, 0)
        if (row[0] != item or row[2] != pocket or tuple(row[8:11]) != reservation
                or row[6].bit_count() != 31 + displayed):
            raise ValueError(f'Bellpoint ownership at {t}')
        if t >= 720:
            menu = 0
            if step == 0 and exchange and 1252 <= t < 1476:
                menu = 59
            elif step == 0 and not exchange and 1062 <= t < 1336:
                menu = 55
            elif step == 1 and 1082 <= t < 1336:
                menu = 56
            if row[3] != menu:
                raise ValueError(f'Keypad at {t}')
    if saving and (rows[saving-1][14] != 6 or rows[saving][7] != 8):
        raise ValueError(f'R{run} incomplete interaction')


def verify(directory, traces, item, final):
    index, x = (1, 40) if item == MODELS[0] else (5, 43)
    start, generation = (924, 21) if final else (899, 19)
    for run, initial, inv, outside in snapshots(directory, item, index, x, start, generation):
        expected = initial.copy()
        pockets = bytearray(initial['Player 1 pockets'])
        dresser = bytearray(initial['Player 1 dresser'])
        if struct.unpack_from('<I', dresser, 159*4)[0] != EMPTY:
            raise ValueError('Occupied shelf')
        struct.pack_into('<I', pockets, 48, EMPTY if outside else item)
        if outside:
            struct.pack_into('<I', dresser, 159*4, item)
        expected['Player 1 pockets'] = bytes(pockets)
        expected['Player 1 dresser'] = bytes(dresser)
        if expected != inv:
            raise ValueError(f'Unexpected inventory after R{run}')
        length = {0: 2240 if final and item == MODELS[1] else 1800,
                  1: 2240, 2: 1800, 3: 3000}[run-start]
        # T's first 9,000-Bell withdrawal did not save. Check that the
        # next boot still had the credit before accepting the saved retry.
        capture = run
        if run == 925 and item == MODELS[1]:
            first = read(traces/'Pa925.bin', 3000)
            if any(r[15] or r[7] == 8 for r in first):
                raise ValueError('Expected an unsaved first attempt')
            balance(first[-1], WALLET+9000, 0)
            capture = 928
        cold(read(traces/f'Pa{capture}.bin', length), item, run)


def compare(house, town):
    releases = []
    for t in range(720, len(house)):
        a, b = house[t], town[t]
        for field in range(16):
            if field in (6, 14):
                continue
            if a[field] != b[field]:
                raise ValueError(f'Field {field} differs at {t}')
        if (196 if a[14] in (98, 99, 67) else a[14]) != b[14]:
            raise ValueError(f'Player action differs at {t}')
        if a[6] != b[6]:
            if (a[6] and a[6] != house[t-1][6]) or (b[6] and b[6] != town[t-1][6]):
                raise ValueError(f'Sound start differs at {t}')
            releases.append(t)
    return releases


def presses(rows):
    for k, length in enumerate((1, 2, 3, 5, 8, 9, 12, 16, 17, 18)):
        t = 740 + 300*k
        for i, row in enumerate(rows[t:t+300]):
            if bool(row[7] & 1) != (i < length):
                raise ValueError(f'Input at {t+i}')
            balance(row, WALLET, 0)
        if length == 18:
            if any(r[14] == 15 or r[6] or r[13] for r in rows[t:t+300]):
                raise ValueError('Sustained grab started a service')
            continue
        entry = t + max(2, length) + 1
        if (rows[entry][14] != 15 or rows[entry+1][6] != 0x1000960
                or rows[entry+1][13] != 1 or rows[t+250][14] != 6
                or not any(r[6] == 0x1000961 for r in rows[t:t+250])):
            raise ValueError(f'Failed reach or dismissal at {t}')


def transfers(rows, run, item):
    exchange = run == 922
    start = 0 if exchange else LIMIT - (123 if item == MODELS[0] else 99)
    transfer = 9000 if exchange else LIMIT-start
    tick = 1465 if exchange else 1325
    for r in rows[720:]:
        t = r[1]
        converted = t >= tick
        withdrawn = 123 if t >= 2725 else 0
        credit = transfer if converted else 0
        balance(r, WALLET - (0 if exchange else credit) + withdrawn, start+credit-withdrawn)
        coupons = (9 if converted else 12) if exchange else 14
        if r[8] != coupons:
            raise ValueError(f'Coupon mismatch at {t}')
        menu = 56 if 2482 <= t < 2736 else 0
        if exchange and 1252 <= t < 1476:
            menu = 59
        if not exchange and 1062 <= t < 1336:
            menu = 55
        if r[3] != menu:
            raise ValueError(f'Unexpected keypad at {t}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profiles', type=Path, nargs=4, help='A B C D trace directories')
    parser.add_argument('--cold', type=Path, nargs=4, metavar=('FIRST', 'FINAL', 'S', 'T'))
    parser.add_argument('--strict-audio', action='store_true',
                        help='Fail even on a difference in native handle release')
    args = parser.parse_args()
    count = 0
    if args.cold:
        first, final, s, t = args.cold
        for label, folder, item in zip('ST', (s, t), MODELS):
            verify(first/label, folder, item, False)
            verify(final/label, folder, item, True)
            print(f'{item:04X} verified deposit, withdrawal and pickup across restarts')
    a, b, c, d = args.profiles
    for run in range(919, 924):
        for item, folders in zip(MODELS, ((b, d), (a, c))):
            house, town = (read(path/f'Pa{run}.bin', 4000) for path in folders)
            for rows in (house, town):
                pickup = 2171 if run == 923 else 3801
                if rows[720][0] != item or rows[720][2] != EMPTY or rows[pickup][2] != item:
                    raise ValueError(f'R{run} failed display or pickup')
                if run == 919:
                    presses(rows)
                elif run == 923:
                    if rows[960][14] != 15 or rows[1204][14] != 6:
                        raise ValueError('Missing boundary dialogue')
                    for row in rows[720:]:
                        balance(row, WALLET, LIMIT if item == MODELS[1] else 0)
                        if row[3] or row[8] != 14:
                            raise ValueError('Unexpected access at account boundary')
                elif run == 920:
                    for i in range(10):
                        start = 740 + 300*i
                        short = item == MODELS[0]
                        early = i < (5 if short else 6)
                        close = start + (74 if short else 80) + i + (122 if early else 92)
                        press = start + (74 if short else 80) + i
                        if rows[press][7] != 2 or rows[press-1][7]:
                            raise ValueError(f'Wrong B input at {press}')
                        if rows[close][6] != 0x1000961 or rows[close-1][6]:
                            raise ValueError(f'B response at {close}')
                else:
                    transfers(rows, run, item)
            releases = compare(house, town)
            count += len(releases)
            print(f'R{run} {item:04X} matched. Sound release differences {releases}')
    if args.strict_audio and count:
        raise SystemExit(f'Native handle differed on {count} samples')


if __name__ == '__main__':
    main()
