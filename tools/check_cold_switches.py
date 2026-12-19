"""Validate cold startup, interaction and save state for all 136 switch cases."""
import csv
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_cold_slides import KEY, PREFIX
from check_floor_poses import ROW
from check_group_lights import SITES
from check_layout import check_buildings, check_town, decode, pending_candidate, resident_key
from check_recovery import inventories

# One column per save. Eight repeats fill the last row.
ITEMS = tuple(int(x, 16) for x in """
302E 3030 3034 3036 3038 303B 303E 3098 2B08 2B0F 2B10 2B34 2B3E 2BB0 2C1A 2C66
2C90 2C95 2C9D 2D3C 2D40 2DA5 2E5E 2F1A 304C 3075 30B5 2B03 2B0C 2C1E 2C2B 2C44
2D0E 2D9B 2E54 2E77 2EBA 2EFD 304A 304B 306B 30B8 2AC3 2AF9 2AFA 2B07 2B2E 2B33
2B35 2B36 2B3C 2B4F 2B54 2B69 2B7F 2B83 2B98 2B9C 2BAB 2C09 2C0A 2C19 2C20 2C2A
2C31 2C3F 2C43 2C61 2C64 2C68 2C74 2C75 2C7B 2C7C 2C83 2C88 2C8B 2C8C 2C94 2C97
2C9E 2CA0 2D01 2D02 2D06 2D07 2D0C 2D10 2D23 2D24 2D2A 2D2B 2D30 2D38 2D45 2D54
2D56 2D57 2D64 2D66 2D68 2D9E 2E1B 2E23 2E27 2E2F 2E32 2E36 2E55 2E5F 2E61 2E69
2E6E 2E79 2E9C 2EB7 2EDF 2EE1 2EE3 2F38 2F3A 2F87 2FCE 2FDF 2FF5 3017 3018 301B
3027 3074 3080 3081 3086 3087 309C 30B4 3027 3074 3080 3081 3086 3087 309C 30B4
""".split())
WARM = {0x2b36, 0x2c19, 0x2c1a}


def references():
    with (Path(__file__).resolve().parents[1]/'docs/switches.csv').open(newline='') as src:
        refs = {int(r['item'], 16): int(r['kind']) for r in csv.DictReader(src)}
    if len(refs) != 136 or set(refs) != set(ITEMS):
        raise ValueError('Switch catalogue changed')
    return refs


def layout(col, cycle):
    return {i: (item, x, z, 0, 1+(i+col+col//8+cycle)%2, 0)
            for i, (item, (x, z)) in enumerate(zip(ITEMS[col::16], SITES))}


def expected_clip(item, age):
    if item in WARM and 7 <= age < 104:
        return 608 if age < 72 else 609
    return 159 if 2 <= age < 8 else 12


def check_play(play, records, refs, baseline):
    first = {}
    wrong = 0
    for t, row in enumerate(play[:1650]):
        age = (t-320)%140 if 320 <= t < 1580 else 140
        target = records[(t-320)//140][0] if age < 140 else 0
        if t >= 250 and (row[4] != int(age < 5) or row[5] != expected_clip(target, age)):
            raise ValueError(f'Input or clip at {t}, item {target:04X}, got {row[4:7]}')
        for j, (item, _, _, _, power, _) in records.items():
            k = 8+5*j
            if j not in first:
                if not row[k] and t < 25:
                    continue
                first[j] = t
            initial = power-1
            elapsed = t-326-140*j
            on = initial ^ int(elapsed >= 0)
            kind = refs[item]
            coast = kind == 7 and initial and 0 <= elapsed < 10
            state = 2 if coast else on
            pending = t == first[j]
            flag = on
            if pending and baseline and not on and kind in (2, 6, 61):
                flag = 1
                wrong += 1
            expected = (item, 0 if pending else state, flag, on+1, 120 if pending else 0)
            if row[k:k+5] != expected:
                raise ValueError(f'{item:04X} at {t}, expected {expected}, got {row[k:k+5]}')
    return wrong


def check_save(prior, post, col, cycle, inv):
    data = (post/'garden_plus.dat').read_bytes()
    check_buildings(data)
    check_town(data)
    if inventories(data) != inv or resident_key(data, 1) != KEY:
        raise ValueError('Inventory or resident changed')
    for step in (cycle, cycle+1):
        gen = step+40
        name = f'{PREFIX}-{gen%2}.bin'
        raw = (post/name).read_bytes()
        if decode(raw, KEY, gen%2) != (gen, layout(col, step)):
            raise ValueError(f'Layout generation {gen}')
        if step == cycle and raw != (prior/name).read_bytes():
            raise ValueError('Previous layout changed')
    stamp = tuple(struct.unpack_from('<I', data, i)[0] for i in (0xa0, 0x6c28))
    journal = (post/f'{PREFIX}.pending').read_bytes()
    if raw != journal[:1816] or not pending_candidate(journal, KEY, stamp, inv['Player 1 dresser'], gen-1):
        raise ValueError('Missing matching recovery copy')


def compare(root):
    refs = references()
    wrong = 0
    for col in range(16):
        batch = col//8
        lab = 'ABCDUVYZ'[col%8]
        seed = root/f'power{batch}{lab}'
        inv = inventories((seed/'garden_plus.dat').read_bytes())
        prior = seed
        for start, cycle in ((2114, 0), (2120, 0), (2120, 1), (2120, 2)):
            run = start+3*batch+cycle
            f = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
            rows = list(ROW.iter_unpack(f.read_bytes()))
            play = [r for r in rows if r[3] != 0xffffffff]
            post = root/f'mount{run}{lab}/post'
            if (len(rows) != 4400 or len(play) < 1912 or
                    any(t != r[1] or r[0] != col%8 for t, r in enumerate(rows)) or
                    any(t != r[3] or r[7] != cycle+40 for t, r in enumerate(play[:1650])) or
                    [k for k, _ in groupby(rows, lambda r: r[2])] != [94, 99, 0, 96, 94]):
                raise ValueError(f'Incomplete boot R{run} {lab}')
            try:
                wrong += check_play(play, layout(col, cycle), refs, start == 2114)
                check_save(prior, post, col, cycle, inv)
            except ValueError as exc:
                raise ValueError(f'R{run} {lab}: {exc}') from exc
            if start == 2120:
                prior = post
    print(f'{wrong} initial flag mismatches before fix. 136 models, 432 switches, 48 saves after fix.')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
