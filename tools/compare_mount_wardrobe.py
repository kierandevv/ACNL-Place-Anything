"""Check mounted furniture through the native wardrobe, R1948-55."""
import argparse
from pathlib import Path
import struct

from compare_mount_recovery import EMPTY, snapshot
from compare_turn_pickup import read


def wardrobe(root):
    """Exercise the wardrobe menu while the wall flag is off."""
    for i in range(4):
        folder = root/f'azdense{i}/user/sdmc/Vapecord'
        for run in range(1948, 1952):
            child = bool(run % 2)
            undo = run >= 1950
            original = root/f'mount{1924 if undo else 1925}{i}/post'
            initial = snapshot(original)
            item, panel = initial[2][158][0], initial[2][159][0]
            model = item if undo else item+1
            rows = read(folder/f'Pa{run}.bin', 1600)
            if rows[390][3] != 1 or rows[820][3] != 2:
                raise ValueError('Missing open or close request')
            for t, r in enumerate(rows[340:], 340):
                moved = t >= 635 and (not undo or t < 755)
                expected = (item if child else panel) if moved else EMPTY
                if (r[2], r[5], r[6]) != (expected, EMPTY if moved and child else item,
                                         EMPTY if moved and not child else panel):
                    raise ValueError(f'Wrong pocket or shelf in {run}/{i} at {t}')
                detached = not undo and t >= 837
                mount = 0 if detached else model
                support = 0 if detached and not child else panel
                count = int(bool(mount)) + int(bool(support))
                if (r[0], r[10]) != (count, count+1):
                    raise ValueError(f'Wrong layout in {run}/{i} at {t}')
                if t < 1060 or t >= 1440:
                    if (r[4], r[7], r[8]) != (count+1, support, mount):
                        raise ValueError(f'Wrong live models in {run}/{i} at {t}')
                if 1190 <= t < 1300 and any((r[4], r[7], r[8])):
                    raise ValueError(f'Failed to unload in {run}/{i} at {t}')
            saved = root/f'mount{run}{i}/post'
            for file in original.glob('Outdoor-*'):
                if (saved/file.name).read_bytes() != file.read_bytes():
                    raise ValueError(f'Unexpected write to {file.name}')
            # The game updates unrelated town bytes even without Save and Quit.
            # Check all resident inventories, checksums and layout ownership.
            if snapshot(saved) != initial:
                raise ValueError(f'Unexpected saved inventory or layout in {run}/{i}')
    print('Eight withdrawals and eight reversed transfers passed across distance streaming')


def saved_withdrawal(root, i, run):
    folder = root/f'azdense{i}/user/sdmc/Vapecord'
    bag, gen, pieces, links = snapshot(root/f'mount1925{i}/post')
    child = run == 1953
    item, panel = pieces[158][0], pieces[159][0]
    if links != {158: 159} or len(pieces) != 2:
        raise ValueError('Unexpected mounted item fixture')
    # The driver relocates both loans to visible storage and supplies a
    # kiddie wardrobe in the free pocket before using Display.
    slots = list(struct.unpack('<180I', bag['Player 1 dresser']))
    slots[2], slots[159] = panel, slots[2]
    slots[8], slots[158] = item, slots[8]
    if slots[157] != EMPTY:
        raise ValueError('No space for the test wardrobe')
    slots[157] = 0x2a44
    returned = item if child else panel
    slots[8 if child else 2] = EMPTY
    bag['Player 1 dresser'] = struct.pack('<180I', *slots)
    pockets = bytearray(bag['Player 1 pockets'])
    if struct.unpack_from('<I', pockets, 48)[0] != EMPTY:
        raise ValueError('Expected free test pocket')
    struct.pack_into('<I', pockets, 48, returned)
    bag['Player 1 pockets'] = bytes(pockets)
    remaining = {157: (0x2a44, 43, 27, 0, 0, 0)}
    if child:
        remaining[2] = pieces[159]
    rows = read(folder/f'Pa{run}.bin', 1360)
    if rows[1130][3] != 8 or rows[1238][3] != 1 or rows[1132][15] != 15:
        raise ValueError('Save input missing')
    for t in range(340, 1130):
        r = rows[t]
        if r[2] != (returned if t >= 635 else EMPTY):
            raise ValueError(f'Wrong withdrawn item at {t}')
        if r[5:7] != ((item, panel) if t < 635 else (slots[8], slots[2])):
            raise ValueError(f'Wrong dresser transfer at {t}')
        if t < 837:
            if (r[0], r[4], r[7], r[8], r[10]) != (2, 3, panel, item+1, 3):
                raise ValueError(f'Early detachment at {t}')
        elif (r[0], r[4], r[7], r[8], r[10]) != (int(child), len(remaining), panel if child else 0, 0, len(remaining)):
            raise ValueError(f'Wrong survivors at {t}')
    for trial in (run, run+2):
        if snapshot(root/f'mount{trial}{i}/post') != (bag, gen+1, remaining, {}):
            raise ValueError(f'Wrong saved inventory or layout in {trial}/{i}')
    cold = read(folder/f'Pa{run+2}.bin', 1600)
    for t, x, z in ((300, 1296, 1007), (900, 2096, 2144), (1450, 1296, 1007)):
        if abs(cold[t][9]-x) > 16 or abs(cold[t][11]-z) > 16:
            raise ValueError(f'Missed distance checkpoint at {t}')
    for t, r in enumerate(cold):
        if (r[0], r[2], r[3], r[5], r[6], r[8], r[10]) != (
                int(child), returned, 0, slots[8], slots[2], 0, len(remaining)):
            raise ValueError(f'Lost withdrawal after restart at {t}')
        if 300 <= t < 540 or t >= 1450:
            if (r[4], r[7]) != (len(remaining), panel if child else 0):
                raise ValueError(f'Missing survivor at {t}')
        if 800 <= t < 1020 and (r[4] or r[7]):
            raise ValueError(f'Failed to unload at {t}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    wardrobe(root)
    for run in (1952, 1953):
        for i in range(4):
            saved_withdrawal(root, i, run)
    print('Eight wardrobe saves and cold restarts passed')
