"""Cold tabletop appliances in EUR WA Azahar, R2145–47."""
import csv
from itertools import groupby
from pathlib import Path
import struct
import sys

from check_floor_poses import ROW, references
from check_recovery import inventories
from check_table_power import check_save

ITEMS = tuple(int(x, 16) for x in """
2A96 2E37 2E63 30A6 30C6 2D31 2DF7 2A96
2B55 2B84 2B85 2B86 2BF4 2C1B 2C32 2CA5
2D00 2D3A 2D5D 2D9C 2DA9 2E88 2EDC 2EE0
2EE2 2EE7 2EED 2F06 2F21 2F63 2F9B 2FB5
2FF9 2BF4 2C1B 2B55 2D9C 2DA9 2CA5 2B84
""".split())
PARENTS = (0, 1, 2, 2, 3)
TV = (0x2d31, 0x2df7)
METRONOME = 0x2bf4
VCR = 0x2c1b


def layout(n, step):
    records = {i: (0x29f0, 40+2*(i%2), 25+4*(i//2), (n+i)%4, 0, 0) for i in range(4)}
    if step < 3:
        for k, item in enumerate(ITEMS[n::8]):
            x = (40, 42, 40, 41, 42)[k]
            records[k+4] = (item, x, 26+4*(k >= 2), 0, 1+(n+k+step)%2, 0)
    return records


def indoor_cues():
    cues = {}
    with (Path(__file__).resolve().parents[1]/'docs/appliances.csv').open(newline='') as src:
        for row in csv.DictReader(src):
            item = int(row['item'], 16)
            if item not in ITEMS:
                continue
            sounds = {int(t): int(c, 16) for c, t in
                      (p.split('@') for p in row['house cached cues'].split())}
            for entry in row['house switch'].split():
                phase, time = map(int, entry.split('@'))
                if phase in (0, 2):
                    cues[item, phase+1] = sounds[7 if item == 0x2e88 else time]
    return cues


def actor(row, k):
    b = 8+9*k
    return struct.unpack('<HBBBBH3fHH3I', struct.pack('<9I', *row[b:b+9]))


def transition(item, power, ready, switch, durations, cues):
    if item == METRONOME:
        if power == 1:
            return 48, [(ready, 2), (switch, 3), (switch+21, 4)], None
        coast = switch+(ready-switch)%40
        return 48, [(ready, 4), (switch, 0), (coast, 1), (coast+21, 2)], None
    if item in TV:
        return 41, [(ready, power-1), (switch, 2-power)], 0x100095d+power
    end = 5-2*power
    if item == VCR:
        kind, duration, cue = 42, 11, 0x1000869+power
    else:
        kind, duration = durations[item, end]
        cue = cues[item, end]
    return kind, [(ready, 4-end), (switch, end-1), (switch+duration, end)], cue


def beats(start, stop):
    return [(t, 0x1000865+int(i%4 == 0)) for i, t in enumerate(range(start, stop, 20))]


def check_piece(play, k, record, pickup, durations, cues):
    item, x, z, _, power, _ = record
    first = next((t for t in range(25) if actor(play[t], k)[0]), None)
    if first is None:
        raise ValueError(f'Missing actor {item:04X}')
    switch = 326+220*k
    ready = first+1
    kind, phases, cue = transition(item, power, ready, switch, durations, cues)
    stop = switch-2 if pickup else 1650
    starts = []
    previous = (0, 0, 0)
    for t in range(first, 1650):
        row = play[t]
        actual = actor(row, k)
        if t >= stop:
            if any(actual):
                raise ValueError(f'Actor after transfer {item:04X} at {t}')
            continue
        pose = 0
        for when, state in phases:
            if t >= when:
                pose = state
        saved = power if t < switch else 3-power
        parent = 65535 if t == first else row[56+PARENTS[k]] >> 16
        expected = (item, pose, kind, saved, 120 if t == first else 0, 0,
                    x*32+(32 if k == 0 else 16), 136, z*32+16, parent)
        if actual[:10] != expected:
            raise ValueError(f'At {t}: expected {expected}, got {actual[:10]}')
        for old, current in zip(previous, actual[11:]):
            if current and old != current:
                starts.append((t, current))
        previous = actual[11:]
    if item == METRONOME:
        if pickup:
            wanted = beats(ready, stop) if power == 2 else []
        elif power == 1:
            wanted = beats(switch+22, stop)
        else:
            coast = phases[2][0]
            wanted = beats(ready, coast)+[(coast+1, 0x1000866)]
    else:
        wanted = [] if pickup else [(switch, cue)]
    if starts != wanted:
        raise ValueError(f'Cues {item:04X}: {starts[-5:]}, expected {wanted[-5:]}')
    return len(starts)


def check_play(play, records, step, durations, cues):
    mask = 0
    for t, row in enumerate(play[:1650]):
        age = (t-320)%220 if 320 <= t < 1420 else 220
        action = 2048 if step == 2 else 1
        clip = 12
        if 2 <= age < (32 if step == 2 else 8):
            clip = 166 if step == 2 else 159
        if step == 2 and age == 4:
            mask |= 1 << (4+(t-320)//220)
        if t >= 250 and (row[4] != action*int(age < 5) or row[5] != clip or row[60] != mask):
            raise ValueError(f'Input, clip or pockets at {t}')
        if age == 0:
            k = (t-320)//220
            x, z = records[k+4][1:3]
            if step == 1 and k == 0:
                x += 1
            px, pz = struct.unpack('<ff', struct.pack('<II', *row[61:63]))
            if int(px//32) != x or int(pz//32) != z+1 or row[63] != 32768:
                raise ValueError(f'Contact at {t}')
        if t >= 25:
            slots = [r >> 16 for r in row[56:60]]
            if any(r & 65535 != 0x29f0 for r in row[56:60]):
                raise ValueError(f'Missing support at {t}')
            slots.extend(actor(row, k)[10] for k in range(5) if row[8+9*k])
            if len(set(slots)) != len(slots) or max(slots) >= 38:
                raise ValueError(f'Native slot mismatch at {t}')
    return sum(check_piece(play, k, records[4+k], step == 2, durations, cues) for k in range(5))


def trace(root, lab, run):
    path = root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin'
    fmt = struct.Struct('<32I') if run >= 2148 else ROW
    rows = list(fmt.iter_unpack(path.read_bytes()))
    play = [r for r in rows if r[3] != 0xffffffff]
    if (len(rows) != (6200 if run >= 2148 else 4400) or
            any(t != r[1] or r[0] != 'ABCDUVYZ'.index(lab) for t, r in enumerate(rows)) or
            any(t != r[3] for t, r in enumerate(play))):
        raise ValueError('Incomplete boot')
    if run >= 2148:
        if len(play) < 3400 or any(r[2] != 3 for r in play):
            raise ValueError('Missing indoor samples')
    elif (len(play) < 1912 or any(r[7] != 40+run-2145 for r in play[:1650]) or
          [k for k, _ in groupby(rows, lambda r: r[2])] != [94, 99, 0, 96, 94]):
        raise ValueError('Missing outdoor samples')
    return play


def indoor(root):
    taps = {}
    pickup = {}
    aligned = {}
    repeated = {}
    for n, lab in enumerate('ABCDUVYZ'):
        play = trace(root, lab, 2148)
        repeat = trace(root, lab, 2149)
        for start in range(520, 3400, 720):
            rows = play[start:start+720]
            item = rows[0][9]
            if item in pickup or rows[0][8] != item or rows[710][11] or not rows[710][10]:
                raise ValueError(f'Unexpected indoor item {item:04X}')
            for tap in (280, 500):
                key = item, rows[tap][12]
                if key in taps:
                    raise ValueError(f'Unchanged indoor state {item:04X}')
                taps[key] = rows[tap:tap+150]
                if repeat[start][9] == item:
                    other = repeat[start+tap:start+tap+150]
                    if any(a[4:6] != b[4:6] or a[12] != b[12] or not b[11] or b[10] != b[14]
                           for a, b in zip(taps[key], other)):
                        raise ValueError(f'Indoor repeat changed state {item:04X}')
                    repeated[key] = other
            pickup[item] = rows[660:700]
        if n < 2:
            tap = 1520+(56 if n == 0 else 32)
            aligned[n] = repeat[tap:tap+150]
    if set(pickup) != set(ITEMS):
        raise ValueError('Incomplete tabletop comparison')
    if len(repeated) != 60:
        raise ValueError('Incomplete indoor repeats')
    endings = 0
    for key, rows in repeated.items():
        diffs = [i for i, r in enumerate(rows) if sorted(r[15:18]) != sorted(taps[key][i][15:18])]
        if diffs:
            check_ending([r[15:18] for r in rows], [r[15:18] for r in taps[key]], diffs)
            endings += 1
    print(f'{endings} one-update handle differences across {len(repeated)} indoor repeats')
    return taps, pickup, aligned


def check_ending(first, second, diffs):
    if len(diffs) != 1 or not 7 <= diffs[0] < len(first)-1:
        raise ValueError(f'Unexpected handle changes {diffs}')
    age = diffs[0]
    a, b = first[age], second[age]
    if (sorted(a if any(a) else b) != sorted(first[age-1]) or
            bool(any(a)) == bool(any(b)) or any(first[age+1]) or any(second[age+1])
            or not any(first[age-1]) or not any(second[age-1])):
        raise ValueError(f'Unexpected cue change at {age}')


def compare_tap(rows, play, k, t):
    differences = []
    for age, row in enumerate(rows):
        outdoor = play[t+age]
        child = actor(outdoor, k)
        if (not row[11] or row[10] != row[14] or not row[10] or
                row[19] != 0x41c00000 or row[8] != 0x7ffe or
                (row[9], row[12], row[13]) != child[:3] or
                row[4:6] != outdoor[4:6]):
            raise ValueError(f'Indoor comparison at {t+age}, item {child[0]:04X}')
        if sorted(row[15:18]) != sorted(child[11:]):
            differences.append(age)
    return differences


def paired(play, k, step, refs):
    taps, pickup, aligned = refs
    t = 320+220*k
    item, phase = actor(play[t], k)[:2]
    if step == 2:
        if any(r[4:6] != play[t+i][4:6] for i, r in enumerate(pickup[item])):
            raise ValueError(f'Pickup clip {item:04X}')
        return None
    rows = taps[item, phase]
    if item == METRONOME and phase == 4:
        rows = aligned[int(k == 1)]
    diff = compare_tap(rows, play, k, t)
    if diff:
        room = [r[15:18] for r in rows]
        town = [actor(r, k)[11:] for r in play[t:t+len(rows)]]
        check_ending(room, town, diff)
        age = diff[0]
        return item, phase, age, int(any(town[age]))-int(any(room[age]))
    return None


def compare(root):
    durations = references()
    cues = indoor_cues()
    total = 0
    refs = indoor(root)
    deltas = []
    for n, lab in enumerate('ABCDUVYZ'):
        prior = root/f'poseTop{lab}'
        inv = inventories((prior/'garden_plus.dat').read_bytes())
        for step in range(3):
            run = 2145+step
            records = layout(n, step)
            post = root/f'mount{run}{lab}/post'
            try:
                play = trace(root, lab, run)
                total += check_play(play, records, step, durations, cues)
                for k in range(5):
                    delta = paired(play, k, step, refs)
                    if delta:
                        deltas.append(delta)
                check_save(prior, post, step, records, layout(n, step+1), inv)
            except ValueError as exc:
                raise ValueError(f'R{run} {lab}: {exc}') from exc
            prior = post
    print('One-update handle endings:', [(f'{item:04X}', state, age, delta) for item, state, age, delta in sorted(deltas)])
    print(f'{len(set(ITEMS))} models, {total} cue starts, 80 switches, 40 pickups, 24 saves')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
