"""R2138–44 control runs for the R2133 tabletop contact change."""
import math
from pathlib import Path
import struct
import sys

from check_cold_slides import KEY
from check_floor_poses import ROW
from check_layout import check_buildings, check_town, resident_key
from check_recovery import inventories


def xy(row, start):
    return struct.unpack('<ff', struct.pack('<II', *row[start:start+2]))


def villagers(row):
    found = {row[i]: xy(row, i+1) for i in range(21, 57, 3) if row[i]}
    if len(found) != row[20] or not found:
        raise ValueError('Incomplete villager list')
    return found


def read(root, lab, run):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    rows = list(ROW.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != (4400 if run == 2133 else 3300) or len(play) < 1450 or
            any(t != r[1] or r[0] != 'ABCDUVYZ'.index(lab) for t, r in enumerate(rows)) or
            any(t != r[3] or r[2] for t, r in enumerate(play))):
        raise ValueError('Incomplete trace')
    return play


def check_files(root, seed, lab, run):
    post = root/f'mount{run}{lab}/post'
    data = (post/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    if inventories(data) != inventories((seed/'garden_plus.dat').read_bytes()) or resident_key(data, 1) != KEY:
        raise ValueError('Unexpected owner or inventory change')
    def files(path):
        return {p.name: p.read_bytes() for p in path.glob('Outdoor-*') if p.is_file()}
    if files(seed) != files(post):
        raise ValueError('Layout or pending journal changed')


def check_window(play, run, n):
    loaded = run == 2138 or run%2 == 1
    for t in range(850, 970):
        r = play[t]
        if r[4] != int(920 <= t < 925) or r[8] or r[9]:
            raise ValueError(f'Unexpected hand or stick input at {t}')
        if r[11] != (4095 if loaded else 0) or r[7] != 40+int(loaded):
            raise ValueError(f'Wrong layout or actor mask at {t}')
        villagers(r)
    if xy(play[880], 61) != (1296, 1007):
        raise ValueError('Incorrect player start')
    x = 1294-4*(n%4)
    z = 1007+6*(n//4)
    npc = play[880][57]
    if run == 2138:
        if npc or any(math.dist((1296, 1007), p) <= 31 for r in play[880:921]
                      for p in villagers(r).values()):
            raise ValueError('Unexpected contact in unforced control')
    elif run in (2139, 2140):
        if (villagers(play[880])[npc] != (x, z) or
                villagers(play[881])[npc] != villagers(play[879])[npc]):
            raise ValueError('Expected rejected one-poll placement')
    else:
        for t in range(860, 920 if run >= 2143 else 881):
            goal = x + (max(t-880, 0)*0.56 if run >= 2143 else 0)
            if math.dist(villagers(play[t])[npc], (goal, z)) > .001:
                raise ValueError(f'Wrong villager start at {t}')
    if run <= 2140 and any(xy(r, 61) != (1296, 1007) for r in play[880:921]):
        raise ValueError('Unexpected player displacement in control')
    if any(r[5:7] != (12, 6) for r in play[880:921]):
        raise ValueError('Player was not idle before the tap')
    if loaded:
        check_target(play)
    return xy(play[920], 61)


def check_target(play):
    x, _ = xy(play[920], 61)
    target = int(x//32)-40
    if target not in (-1, 0, 1) or play[920][63] != 32768:
        raise ValueError('Unexpected approach')
    before = play[919][12:20]
    if before[4:6] != (0x02012d9e, 0x01002e91):
        raise ValueError('Unexpected switch states before approach')
    for t in range(920, 970):
        clip = 159 if target >= 0 and 922 <= t < 928 else 12
        expected = list(before)
        if target >= 0 and t >= 926:
            expected[4+target] = (0x01002d9e, 0x02012e91)[target]
        if play[t][5] != clip or play[t][12:20] != tuple(expected):
            raise ValueError(f'Clip or switch does not match press cell at {t}')


def crossing(play):
    return next((t for t in range(880, 921) if xy(play[t], 61)[0] >= 1312), None)


def check_crossing(old, replay):
    # The original omitted the NPC list. Compare positions and the switched
    # item without attributing the old displacement to a specific actor.
    for rows, boundary, press in ((old, 902, 1322.135), (replay, 900, 1325.28)):
        if (crossing(rows) != boundary or
                not math.isclose(xy(rows[920], 61)[0], press, abs_tol=.01) or
                any(r[5] != 12 or r[6] != 6 or xy(r, 61)[1] != 1007 for r in rows[880:921])):
            raise ValueError('Player was not idle while crossing')
    npc = replay[880][57]
    for t in range(885, 921):
        r = replay[t]
        p = xy(r, 61)
        q = villagers(r)[npc]
        if not (q[0] < p[0] and 29.8 <= math.dist(p, q) <= 30.1 and r[58] == t):
            raise ValueError(f'Lost walking contact at {t}')
    for t in range(920, 970):
        original = tuple((old[t][8+6*k] & 65535, old[t][9+6*k] & 255) for k in (4, 5))
        current = tuple((r & 65535, r >> 24) for r in replay[t][16:18])
        if current != original or current != ((0x2d9e, 2), (0x2e91, 1+int(t >= 926))):
            raise ValueError(f'Neighbour power mismatch at {t}')


def check_empty(play):
    if crossing(play) != 898 or not math.isclose(xy(play[920], 61)[0], 1313.274, abs_tol=.01):
        raise ValueError('Missing empty-ground crossing')
    npc = play[880][57]
    for t in range(882, 899):
        row = play[t]
        d = math.dist(xy(row, 61), villagers(row)[npc])
        if not 30 <= d < 31 or row[58] != t:
            raise ValueError(f'Empty-ground contact lost at {t}')


def compare(root):
    tables = root/'mount2132A/post'
    empty = root/'driftEmpty'
    if (tables/'garden_plus.dat').read_bytes() != (empty/'garden_plus.dat').read_bytes():
        raise ValueError('Control towns differ')
    original = read(root, 'A', 2133)
    for run in range(2138, 2145):
        loaded = run == 2138 or run%2 == 1
        moved = crossed = 0
        for n, lab in enumerate('ABCDUVYZ'):
            try:
                play = read(root, lab, run)
                x, z = check_window(play, run, n)
                check_files(root, tables if loaded else empty, lab, run)
                if run == 2141 and lab == 'D':
                    check_crossing(original, play)
                if run == 2142 and lab == 'D':
                    check_empty(play)
                moved += int(x != 1296 or z != 1007)
                crossed += int(x >= 1312)
            except ValueError as exc:
                raise ValueError(f'R{run} {lab}: {exc}') from exc
        print(f'R{run}: {moved} displaced, {crossed} across the X boundary at the press')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
