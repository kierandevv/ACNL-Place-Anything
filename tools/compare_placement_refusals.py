"""Audit repeated ranch table placement decisions and item transfers in EUR WA."""
from collections import Counter
import csv
from pathlib import Path
import sys

from check_recovery import inventories
from compare_eject import read
from compare_four_cell import SPAN as TURN_SPAN, phase, turn_sample

SPAN = 400
TABLE, EMPTY = 0x29f0, 0x7ffe
BLOCKED, SENT, PERSON = 5, 10, 61
NPC, ACCEPT, FIELD = 2, 4, 5


def decision(row, run, lab, trial):
    event, count = row[3:5]
    controlled = run == 2060 and trial < 8
    flower = controlled and lab == 'D' and trial == 6
    x = 41 if flower else 39 if lab == 'D' else 40
    if count not in (1, 2):
        raise ValueError('Unexpected number of candidate footprints')
    reasons = []
    for i in range(count):
        cell, reason, detail, item = row[8+i*4:12+i*4]
        if cell != ((x-i) << 16 | 29):
            raise ValueError('Wrong candidate footprint')
        reasons.append(reason)
        if reason == NPC and not controlled:
            # Coordinates are truncated to eighths. Allow a sample exactly
            # on the lower margin where truncation can hide a fraction.
            px, pz = (detail >> 16)/8, (detail & 65535)/8
            if not ((x-i)*32-15.5 <= px < (x-i+2)*32+15.5 and 912.5 <= pz < 1007.5):
                raise ValueError('No villager in the recorded clearance area')
        if flower and (detail != (41 << 16 | 29) or item != 0xae):
            raise ValueError('Missing flower control')
    if controlled:
        expected = ([FIELD, FIELD] if flower else [NPC, NPC] if trial in (0, 6)
                    else [NPC, ACCEPT] if trial == 2 else [ACCEPT])
        if reasons != expected:
            raise ValueError('Wrong controlled outcome')
    if flower:
        result, label = BLOCKED, 'flower'
    elif reasons == [NPC, NPC]:
        result, label = (BLOCKED if run == 2059 else PERSON), 'person'
    elif reasons in ([ACCEPT], [NPC, ACCEPT]):
        result, label = SENT, 'first' if count == 1 else 'alternate'
    else:
        raise ValueError(f'Unexplained placement result {reasons}')
    if event != result:
        raise ValueError(f'Expected event {result}, saw {event}')
    return label


def check(rows, run, lab, trial):
    outcome = decision(rows[239], run, lab, trial)
    placed = outcome in ('first', 'alternate')
    for t, row in enumerate(rows):
        live = placed and 138 <= t < 301
        phase = 0 if not live else 1 if t < 184 else 2 if t == 184 else 3
        if row[2] != (EMPTY if live else TABLE) or row[5] != phase:
            raise ValueError(f'Pocket or actor mismatch at {t}')
        if (row[0] == 2048) != (placed and t == 300):
            raise ValueError(f'Wrong Y input at {t}')
        if t >= 138 and (row[3:5] != rows[239][3:5] or row[8:] != rows[239][8:]):
            raise ValueError('Placement decision changed')
    return outcome


def replay(rows, lab, trial, top):
    outcome = decision(rows[239], 2061, lab, trial)
    if outcome == 'person':
        if any(r[2] != TABLE or r[5:7] != (999, 999) for r in rows) or any(r[0] for r in rows[260:]):
            raise ValueError('Refused table was lost or the driver continued')
        return outcome
    for t, row in enumerate(rows):
        expected = (TABLE if t < 138 or t >= 841 else top if
                    260 <= t < 398 or 714 <= t < 800 else EMPTY)
        base = phase(t, 138, 841)
        if 520 <= t < 710:
            buttons, clip, moving, _ = turn_sample(t, -1)
            if row[0] != buttons or row[7] != clip:
                raise ValueError(f'Wrong grip input or clip at {t}')
            if moving:
                base = 3
        if row[2] != expected or row[5:7] != (base, phase(t, 398, 714)):
            raise ValueError(f'Unexpected item or actor phase at {t}')
    return outcome


def compare(root):
    counts = Counter()
    with (Path(__file__).resolve().parents[1]/'docs/tabletop-audit.csv').open(newline='') as src:
        tops = [int(r['item'], 16) for r in csv.DictReader(src) if r['shape'] == '1']
    for run in (2059, 2060, 2061):
        count, span = (10, TURN_SPAN) if run == 2061 else (24, SPAN)
        for lab in 'ABCDUVYZ':
            before = root/f'mount2006{lab}/pre'
            after = root/f'mount{run}{lab}/post'
            bags = [inventories((folder/'garden_plus.dat').read_bytes()) for folder in (before, after)]
            files = [{p.name: p.read_bytes() for p in folder.glob('Outdoor-*') if p.is_file()}
                     for folder in (before, after)]
            if bags[0] != bags[1] or files[0] != files[1]:
                raise ValueError('Saved inventory or layout changed')
            rows = read(root/f'azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin', count*span)
            for trial in range(count):
                try:
                    part = rows[trial*span:(trial+1)*span]
                    if run == 2061:
                        top = tops[4*(trial % 5)+'ABCDUVYZ'.index(lab)//2]
                        result = replay(part, lab, trial, top)
                    else:
                        result = check(part, run, lab, trial)
                except ValueError as e:
                    raise ValueError(f'R{run} {lab} trial {trial+1}: {e}') from e
                counts[run, 'control' if run == 2060 and trial < 8 else 'natural', result] += 1
    for case, count in sorted(counts.items()):
        print(*case, count)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
