"""Audit placement eligibility against a local EUR WA Item/Param/Item.bin."""
import argparse
import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path

SHA256 = 'e34d702b279c57b0a36f66378ad506db939d4c93ff2186fbf52c7a76de3598c3'
FIRST, LAST = 0x29DF, 0x30CB
OBSERVED = {
    0x29E2: 'exotic bench | both seats, alternate placement, stand, pickup and reload',
    0x2A6A: 'polka-dot stool | side approach after a turn, stand, pickup and save',
    0x2E43: 'zodiac rat | two activations, pickup, six-piece reload, tabletop trigger',
    0x2F48: 'sandbox | turn through house visit, push, pull, pickup and save',
    0x3039: 'giant teddy bear | nine cells, turn, push, pull and pickup',
    0x29E4: 'exotic table | two cells, rotation, house visit, push, pull, doorway refusal, two tabletop items',
    0x29E6: 'exotic lamp | tabletop shade on and off, pickup',
    0x2BED: 'ukulele | two tabletop note starts and pickup',
    0x2C46: 'phonograph | tabletop list, play, house return, touch change and pickup',
    0x29E3: 'exotic chair | accepted sit request, pickup after stick exit',
    0x29DF: 'exotic bed | four turns, blocked push, Y pickup',
    0x29EA: 'ranch bed | push, pull, turn, obstruction checks and pickup',
    0x2A44: 'kiddie wardrobe | drag, swap, withdraw displayed wardrobe, save',
    0x2A5E: 'robo stereo | register, 91-song playlist, two-unit transfer during shuffle, stop, house return, pickup',
    0x2C4B: 'hi-fi stereo | two-cell tabletop, playback through independent turn and pickup',
    0x2B22: "judge's bell | two tabletop triggers and return to idle",
    0x2D00: 'pop-up book | close, reopen and restore after house visit',
    0x2D9C: 'bread box | open, close and restore after house visit',
    0x2B7B: 'globe | activation and return to idle after table turn',
    0x2C1B: 'TV with VCR | switched screen off and on beside running laptop',
    0x2BF4: 'metronome | native stop and restart after a table turn',
    0x2D56: 'laptop | screen off and on beside a running TV with VCR',
    0x2B69: 'hamster cage | tabletop pull and two switch changes',
    0x2D31: 'flat-screen TV | independent slide and reload, two-cell tabletop, cold boot, independent turn, broadcast and opposite-end pickup',
    0x2E71: 'Ayers Rock | four-cell tabletop, independent turn, push, cold boot and pickup',
    0x29F0: 'ranch table | four upper items, four turns and simulated withdrawal',
    0x29EF: 'ranch chair | front sit, stand and pickup',
    0x2A24: 'green chair | front, both sides, rear refusal, stand and pickup',
    0x2A28: 'green lamp | shade, point light, house return, both turns, push and pull',
    0x2B42: 'lab chair | idle crash fixed, front sit, stand and pickup',
    0x2C71: 'massage chair | front sit, stand and pickup, massage unverified',
    0x2DA0: 'box corner sofa | both open faces, both backrests, forward and sideways exits, blocked neighbor',
    0x2E51: "space captain's seat | front seat and native stand-up verified",
    0x2F8D: 'massage recliner | front sit, stand and pickup, massage unverified',
    0x2BA3: 'paper tiger | repeated animation, tabletop trigger and pickup',
    0x2BE3: 'conga drum | two successful sound starts, then Y pickup',
    0x2BC7: 'pine chair | front sit, stand, turns, push and pickup',
    0x2C81: 'common bed | lie down, stand, pickup at either end, overlap blocked',
    0x2C7B: 'fan | loop and off handles, saved state, distant restore after cold boot',
    0x2F28: 'desktop TV | two synchronized pictures, independent power, tabletop picture through house visit, independent turns, push, pull and pickup',
}


def gate(kind, mounting, shape, item=0):
    # EUR .code 748374 and 7481CC, followed by Outdoor.cpp eligible().
    if not 0 < kind < 0x56:
        return 'invalid'
    if mounting >> 4 in (4, 5):
        return 'wall'
    size = shape & 15
    if size > 4:
        return 'unknown shape'
    return 'large trial' if size else 'candidate'


def audit(data):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Unrecognized Item.bin. Check the local table revision.')
    rows = []
    for item in range(FIRST, LAST + 1):
        offset = (item - 0x2000) * 30
        record = data[offset:offset + 30]
        if record[10] != 5:
            raise ValueError(f'Unexpected category for {item:04X}')
        status = gate(record[17], record[25], record[23], item)
        rows.append((f'{item:04X}', status, OBSERVED.get(item, 'untested')))
    return rows


def interaction(kind, shape):
    """Dispatch candidates, independent of whether placement is allowed."""
    if kind in (3, 4):
        return "one-shot trigger"
    if kind in (8, 9):
        return 'opening and closing'
    if kind == 15 and shape == 0:
        return 'corner seat'
    if kind == 19 and shape == 0:
        return 'front and side seat'
    if (kind in (16, 19, 20) and shape <= 1) or (kind in (17, 18) and shape == 0):
        return 'front seat'
    if 23 <= kind <= 26:
        return 'regular dresser'
    if kind == 35 and shape == 1:
        return 'single bed'
    if 38 <= kind <= 40:
        return 'music player'
    if kind in (41, 42):
        return 'broadcast'
    if kind == 48:
        return 'metronome'
    if kind == 45:
        return 'instrument'
    if 57 <= kind <= 60:
        return 'clock'
    return 'check actor'


def tabletop(mounting, shape):
    kind = mounting >> 4
    if kind == 1:
        return 'support candidate'
    if kind in (2, 3):
        return {0: 'upper candidate', 1: '2x1 upper trial', 2: '2x2 upper trial'}.get(shape, 'unsupported')
    return ''


def checklist(data, rows):
    for item, gate_name, observation in rows:
        start = (int(item, 16) - 0x2000) * 30
        kind, shape = data[start + 17], data[start + 23] & 15
        yield (item, gate_name, observation, kind, shape, interaction(kind, shape),
               tabletop(data[start + 25], shape))


def test_order(rows):
    """Exercise unseen floor class/shape combinations before repeats."""
    covered = {(row[3], row[4]) for row in rows
               if row[2] != 'untested' and row[1] in ('candidate', 'large trial')}
    first, rest, observed, deferred = [], [], [], []
    for row in rows:
        group = (row[3], row[4])
        if row[1] not in ('candidate', 'large trial'):
            deferred.append(('deferred', *row))
        elif row[2] != 'untested':
            observed.append(('regression', *row))
        elif group not in covered:
            first.append(('new combination', *row))
            covered.add(group)
        else:
            rest.append(('individual check', *row))
    return first + observed + rest + deferred


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--queue', action='store_true', help='Prioritized local CSV for the next test runs')
    output.add_argument('--csv', action='store_true', help='Write the checklist to stdout')
    args = parser.parse_args()
    try:
        data = args.table.read_bytes()
        rows = audit(data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.csv or args.queue:
        out = csv.writer(sys.stdout, lineterminator='\n')
        header = ('item_hex', 'placement_gate', 'eur_wa_azahar_observation',
                      'class', 'shape', 'test_family', 'tabletop')
        details = list(checklist(data, rows))
        out.writerow(('priority', *header) if args.queue else header)
        out.writerows(test_order(details) if args.queue else details)
    else:
        print(f'{len(rows)} furniture IDs, {len(OBSERVED)} with recorded observations')
        for status, count in sorted(Counter(row[1] for row in rows).items()):
            print(f'{status}: {count}')


if __name__ == '__main__':
    main()
