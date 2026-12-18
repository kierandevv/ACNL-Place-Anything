"""Audit placement eligibility against a local EUR WA Item/Param/Item.bin."""
import argparse
import csv
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

SHA256 = 'e34d702b279c57b0a36f66378ad506db939d4c93ff2186fbf52c7a76de3598c3'
FIRST, LAST = 0x29DF, 0x30CB
OBSERVED = {
    0x2A95: 'egg stereo | two-cell tabletop, independent turn and pickup',
    0x2A96: 'egg toy set | two-cell tabletop, independent turn and pickup',
    0x2B0D: 'space shuttle | two-cell tabletop, independent turn and pickup',
    0x2BA8: 'black katana | two-cell tabletop, independent turn and pickup',
    0x2BA9: 'white katana | two-cell tabletop, independent turn and pickup',
    0x2C4A: 'gold stereo | two-cell tabletop, independent turn and pickup',
    0x2C4C: 'high end stereo | two-cell tabletop, independent turn and pickup',
    0x2C4D: 'dice stereo | two-cell tabletop, independent turn and pickup',
    0x2C8F: 'triple bananas | two-cell tabletop, independent turn and pickup',
    0x2C92: 'Pikmin | two-cell tabletop, independent turn and pickup',
    0x2DF7: 'Astro TV | two-cell tabletop, independent turn and pickup',
    0x2E37: 'matryoshka | two-cell tabletop, independent turn and pickup',
    0x2E63: 'snowman matryoshka | two-cell tabletop, independent turn and pickup',
    0x2E73: "Gaudi's lizard | two-cell tabletop, independent turn and pickup",
    0x2E96: 'sunflower stereo | two-cell tabletop, independent turn and pickup',
    0x30A6: 'K.K. guitar case | two-cell tabletop, independent turn and pickup',
    0x30BE: 'carpentry set | two-cell tabletop, independent turn and pickup',
    0x30C6: 'guitar case | two-cell tabletop, independent turn and pickup',
    0x2C43: 'space heater | loop stopped and restarted, no point light',
    0x2C1E: 'kitchen sink | water loop cleared and restart requested, no point light',
    0x2C7C: 'candle | indoor flame and cues compared, tabletop cold boot off and relight',
    0x2CA0: 'festive candle | flames and point light switched, tabletop cold boot off',
    0x302E: 'large cake effect | off and on sound IDs, duration and pickup',
    0x2E61: 'birthday cake | visible flame change, tabletop cold boot off',
    0x2D02: 'oil lamp | visible flame change, no point light, tabletop cold boot off',
    0x2B35: 'sprinkler | sound loop cleared and restarted, no point light',
    0x2FCE: 'garden faucet | water switch, loop cleared and restart requested, cold boot off',
    0x2E77: 'snow machine | visible snow stopped, loop cleared and restarted',
    0x2C19: 'campfire | state changed twice indoors and outdoors with persistent flame and loop',
    0x2C44: 'fireplace | state changed twice indoors and outdoors with persistent flame and loop',
    0x2A35: 'cabin clock | native seconds cue and brief sound handle',
    0x29FE: 'classic clock | bell clock seconds cue and brief sound handle',
    0x2E53: 'space console | continuous meter sound handle',
    0x2BC4: 'juicy-apple clock | native seconds cue, hands unverified',
    0x2FAA: 'outdoor sign | fade, power off and in-memory restore',
    0x2B45: 'amazing machine | both resting poses after two taps',
    0x2E50: 'hologram machine | both resting poses after two taps',
    0x2C40: 'automatic washer | open lid and motor stop after cold boot and house return, empty-hand taps',
    0x2C41: 'washer dryer | both resting poses after two taps',
    0x2ECD: 'shop sign | both resting poses after two taps',
    0x2E56: 'monitor | both resting poses after two taps',
    0x2C7E: 'desk light | light on player, shade, full fade, off and on restore',
    0x2B2B: 'garden gnome | two taps left layout clean after false switch fix',
    0x2C2A: 'mixer | tabletop coast-down and restart',
    0x2E2F: 'hula doll | two tabletop switch changes',
    0x2B7F: 'coffeemaker | two tabletop switch changes',
    0x2B81: 'cash register | two tabletop activations',
    0x2C29: 'toaster | two tabletop activations',
    0x2C28: 'microwave | one tabletop activation',
    0x2CA5: 'aluminum briefcase | tabletop open and close requests',
    0x2D5D: 'makeup case | tabletop open and close requests',
    0x2D3A: 'rice cooker | tabletop open and close requests',
    0x2C32: 'treasure chest | tabletop open and close requests',
    0x2C11: 'compass | two taps indoors and outdoors left the compass idle',
    0x2C58: 'alarm clock | seconds cue and brief sound handle, indoor comparison pending',
    0x2C51: 'round clock | continued ticking through indoor taps, same seconds cue outside',
    0x2ED6: 'toy piano | two tabletop note starts, audio muted',
    0x2D68: 'digital photo frame | two tabletop switch changes',
    0x2B3C: 'merry-go-round | tabletop coast-down and restart',
    0x2D45: 'humidifier | two tabletop switch changes',
    0x2A40: 'modern lamp | two tabletop switch changes, illumination unverified',
    0x29E2: 'exotic bench | both seats, alternate placement, stand, pickup and reload',
    0x2A6A: 'polka-dot stool | side approach after a turn, stand, pickup and save',
    0x2E43: 'zodiac rat | two activations, pickup, six-piece reload, tabletop trigger',
    0x2F48: 'sandbox | turn through house visit, push, pull, pickup and save',
    0x3039: 'giant teddy bear | nine cells, turn, push, pull, pickup, tree, building and cliff refusals',
    0x29E4: 'exotic table | two cells, rotation, house visit, push, pull, doorway refusal, two tabletop items',
    0x29E6: 'exotic lamp | tabletop shade on and off, pickup',
    0x2BED: 'ukulele | two tabletop note starts and pickup',
    0x2C46: 'phonograph | tabletop list, play, house return, touch change and pickup',
    0x29E3: 'exotic chair | accepted sit request, pickup after stick exit',
    0x29DF: 'exotic bed | four turns, blocked push, both rolls, four entries and exits, both blocked sides, Y pickup',
    0x29EA: 'ranch bed | all four entries and exits, blocked exit, push, pull, turn, obstruction checks and pickup',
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
    0x2C71: 'massage chair | seated movement, effect start, stand and pickup',
    0x2DA0: 'box corner sofa | both open faces, both backrests, forward and sideways exits, blocked neighbor',
    0x2E51: "space captain's seat | side entry and exit, rotation, seated loop triggers",
    0x2F8D: 'massage recliner | four headings, footrest, motion, sound starts and exits',
    0x2BA3: 'paper tiger | repeated animation, tabletop trigger and pickup',
    0x2BE3: 'conga drum | two successful sound starts, then Y pickup',
    0x2BC7: 'pine chair | front sit, stand, turns, push and pickup',
    0x2C81: 'common bed | lie down, stand, pickup at either end, overlap blocked',
    0x2C7B: 'fan | loop and off handles, saved state, distant restore after cold boot',
    0x2F28: 'desktop TV | two synchronized pictures, independent power, tabletop picture through house visit, independent turns, push, pull and pickup',
}


# R571, in capture order. See docs/stereo-mix.md for the two longer trials.
STEREO_CYCLES = (
    (0x2ADB, 0x2B82, 0x2C47, 0x2C48, 0x2C4E, 0x2C4F, 0x2C50, 0x2CFE,
     0x2D8A, 0x2DAE, 0x2DEF, 0x2E94),
    (0x2A4B, 0x2A95, 0x2C49, 0x2C4A, 0x2C4B, 0x2C4C, 0x2C4D, 0x2D61,
     0x2E18, 0x2E96, 0x30A0, 0x30C5),
)
for cycle in STEREO_CYCLES:
    for stereo in cycle:
        OBSERVED.setdefault(stereo, 'music player | floor Display, direct playback, stop and Y pickup')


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
        if record[17] not in CLASSES:
            raise ValueError(f'Unmapped furniture class {record[17]} for {item:04X}')
        status = gate(record[17], record[25], record[23], item)
        rows.append((f'{item:04X}', status, OBSERVED.get(item, 'untested')))
    return rows


def read_classes(lines):
    classes = {}
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('//'):
            continue
        match = re.fullmatch(r'ACNL_CLASS\((\d+), (\w+), "([^"]+)"\)', line)
        if not match:
            raise ValueError(f'Invalid families.def line {n}')
        kind, route, label = match.groups()
        kind = int(kind)
        if not 0 < kind < 86 or kind in classes:
            raise ValueError(f'Invalid or repeated furniture class {kind}')
        classes[kind] = (route, label)
    return classes


CLASSES = read_classes((Path(__file__).resolve().parents[1] /
                        'core/families.def').read_text().splitlines())


def interaction(kind, shape, flags=0, effect=0):
    """Metadata selects a test family. Individual actors still need verification."""
    route, label = CLASSES.get(kind, ('Unknown', 'check actor'))
    if route == 'Seat':
        if shape > 1 or (kind in (15, 17, 18) and shape):
            return 'check actor'
        if kind == 19 and shape == 0:
            return 'front and side seat'
    if route == 'Effect':
        return 'effect with point light' if flags & 0x20 else 'effect without point light'
    if route == 'Decor' and flags & 0x30:
        return 'light candidate'
    if route == 'Decor' and effect:
        return 'check decoration effect'
    if route == 'Bed':
        return 'single bed' if shape == 1 else 'double bed'
    return label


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
        effect = int.from_bytes(data[start + 8:start + 10], 'little')
        behavior = interaction(kind, shape, data[start + 27],
                               0 if data[start + 25] >> 4 == 1 else effect)
        yield (item, gate_name, observation, kind, shape, behavior,
               tabletop(data[start + 25], shape))


def representatives(rows):
    """Choose a recorded example if possible for each distinct test case."""
    groups = {}
    for row in rows:
        if row[1] in ('candidate', 'large trial'):
            key = row[3:]  # class, shape, behavior and surface role
            groups.setdefault(key, []).append(row)
    for key, members in sorted(groups.items()):
        observed = [r for r in members if r[2] != 'untested']
        example = (observed or members)[0]
        yield (*key, len(members), len(observed), example[0], example[2])


def test_order(rows):
    """Prioritize uncovered combinations, including distinct mounting and light flags."""
    covered = {row[3:] for row in rows
               if row[2] != 'untested' and row[1] in ('candidate', 'large trial')}
    first, rest, observed, deferred = [], [], [], []
    for row in rows:
        group = row[3:]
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


def check_probe(data, rows, probe):
    """Compare live EUR WA eligible() results with the verified local table."""
    if len(probe) != 4 * len(rows):
        raise ValueError("Incomplete or extra native eligibility records")
    for n, (item, gate_name, _) in enumerate(rows):
        start = (int(item, 16) - 0x2000) * 30
        wall = gate_name == "wall"
        expected = bytes((13 if wall else 4, 0 if wall else data[start + 23] & 15,
                          data[start + 17], data[start + 25]))
        if probe[4*n:4*n+4] != expected:
            raise ValueError(f"Native eligibility or metadata differs for {item}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    parser.add_argument('--probe', type=Path, help='Compare a native eligibility capture')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--groups', action='store_true',
                        help='One representative per class, footprint, behavior and surface role')
    output.add_argument('--queue', action='store_true', help='Prioritized local CSV for the next test runs')
    output.add_argument('--csv', action='store_true', help='Write the checklist to stdout')
    args = parser.parse_args()
    try:
        data = args.table.read_bytes()
        rows = audit(data)
        if args.probe:
            check_probe(data, rows, args.probe.read_bytes())
            print(f'{len(rows)} native eligibility records matched', file=sys.stderr)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.groups:
        out = csv.writer(sys.stdout, lineterminator='\n')
        out.writerow(('class', 'shape', 'test_family', 'tabletop', 'items', 'observed_items',
                      'example_hex', 'example_observation'))
        out.writerows(representatives(checklist(data, rows)))
    elif args.csv or args.queue:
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
