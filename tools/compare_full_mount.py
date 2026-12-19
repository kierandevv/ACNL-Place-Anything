"""Verify fallback pocket ownership, save and fresh boot for R1940-43."""
import argparse
from pathlib import Path
import struct

from compare_mount_recovery import EMPTY, PANEL, read, snapshot


def check_pickups(rows, item, model, panel, fillers):
    low = model in (0x2f81, 0x2e6b, 0x3065)
    taken = 731 if low else 734
    for t, r in enumerate(rows[:1350]):
        upper, base = t < taken, t < 1211
        remaining = int(upper) + int(base)
        shelves = (item if upper else EMPTY, panel if base else EMPTY)
        if r[0] != remaining or r[10] != remaining or r[5:7] != shelves:
            raise ValueError(f'Wrong dresser or layout ownership at {t}')
        if t >= 290 and (r[4], r[7], r[8]) != (remaining, panel if base else 0, model if upper else 0):
            raise ValueError(f'Missing or stale actor at {t}')
        before = (EMPTY, EMPTY) if t < 290 else fillers
        slot14 = fillers[0] if t < 660 else EMPTY if upper else item
        slot15 = fillers[1] if t < 1150 else EMPTY if base else panel
        if (r[2], *r[12:15]) != (*before, slot14, slot15):
            raise ValueError(f'Incorrect transfer at {t}')
        action, clip = 6, 12
        if 351 <= t < 462 or 851 <= t < 962:
            action = 41
        if 731 <= t < 761 or 1211 <= t < 1237:
            action = 196
        if 732 <= t < 762:
            clip = 169 + low
        if 1212 <= t < 1238:
            clip = 37
        if (r[15], r[11]) != (action, clip):
            raise ValueError(f'Wrong action or pickup clip at {t}')
    if any(rows[t][3] != 2048 for t in (350, 730, 850, 1210)):
        raise ValueError('Missing pickup attempt')
    if any(rows[t][3] != 2 for t in (450, 950)):
        raise ValueError('Missing dismissal')
    if rows[1350][3] != 8 or rows[1458][3] != 1:
        raise ValueError('Missing Save and Quit')


def check_profile(root, run, i):
    folder = root/f'azdense{i}/user/sdmc/Vapecord'
    bag, gen, pieces, links = snapshot(root/f'mount{run-16}{i}/post')
    dual = run == 1941
    item = ((0x3057, 0x3064, 0x305a, 0x3067) if dual else (0x29e9, 0x2f81, 0x2a0a, 0x2e6b))[i]
    wide = i == 1 if dual else bool(i % 2)
    panel = 0x2f3c if wide else PANEL
    if links != {158: 159} or len(pieces) != 2 or (pieces[158][0], pieces[159][0]) != (item, panel):
        raise ValueError('Wrong mount fixture')
    pockets = bytearray(bag['Player 1 pockets'])
    words = struct.unpack_from('<16I', pockets)
    if [j for j, w in enumerate(words) if w == EMPTY] != [12, 13] or any(pockets[76:]):
        raise ValueError('Unexpected original pockets')
    fillers = words[14:]
    check_pickups(read(folder/f'Pa{run}.bin', 1580), item, item + dual, panel, fillers)
    result = (*fillers, item, panel)
    struct.pack_into('<4I', pockets, 48, *result)
    bag['Player 1 pockets'] = bytes(pockets)
    dresser = bytearray(bag['Player 1 dresser'])
    struct.pack_into('<II', dresser, 158*4, EMPTY, EMPTY)
    bag['Player 1 dresser'] = bytes(dresser)
    for trial in (run, run+2):
        if snapshot(root/f'mount{trial}{i}/post') != (bag, gen+1, {}, {}):
            raise ValueError(f'Unexpected inventory or layout after {trial}, profile {i}')
    cold = read(folder/f'Pa{run+2}.bin', 1600)
    for t, x, z in ((300, 1296, 1007), (900, 2096, 2144), (1450, 1296, 1007)):
        if abs(cold[t][9]-x) > 16 or abs(cold[t][11]-z) > 16:
            raise ValueError(f'Missed distance checkpoint at {t}')
    for r in cold:
        if (any(r[j] for j in (0, 3, 4, 7, 8, 10)) or r[5:7] != (EMPTY, EMPTY)
                or (r[2], *r[12:15]) != result):
            raise ValueError(f'Stale mount or wrong pockets after restart at {r[1]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    for run in (1940, 1941):
        for i in range(4):
            check_profile(root, run, i)
    print('16 full-pocket refusals, 16 fallback pickups, eight saves and eight cold restarts passed')
