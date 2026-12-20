"""Build and run host tests. Optional inputs are read-only and stay local."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import catalog
import compare
import sound
import verify

ROOT = Path(__file__).resolve().parents[1]


def check_seats(items, indoor):
    """Cross-check the measured seat heights against the two EUR WA tables."""
    if hashlib.sha256(indoor).hexdigest() != 'c8b8556aef6b4272f5d911152267e789186e82e97ebfe163c8bf90ab11cba8a7':
        raise ValueError('Unrecognized ItemIndoor.bin')
    with (ROOT / 'docs/seats.csv').open(newline='') as src:
        seats = list(csv.DictReader(src))
    validate_seats(items, indoor, seats)
    print(f'{len(seats)} seat heights and offsets verified')


def validate_seats(items, indoor, seats):
    seen = set()
    for row in seats:
        item = int(row['item'], 16)
        if item in seen or not catalog.FIRST <= item <= catalog.LAST:
            raise ValueError(f'Unexpected seat {item:04X}')
        seen.add(item)
        index = item - 0x2000
        kind = items[index*30+17]
        shape = items[index*30+23] & 15
        raw = indoor[index*5+3]
        height = raw if 0 < raw < 128 else 16
        measured = tuple(int(row[k]) for k in ('kind', 'shape', 'height', 'seated_distance', 'model_offset'))
        if not 15 <= kind <= 20 or measured != (kind, shape, height, height, height-16):
            raise ValueError(f'Seat measurement mismatch at {item:04X}')
    for item in range(catalog.FIRST, catalog.LAST+1):
        index = item - 0x2000
        if 15 <= items[index*30+17] <= 20 and 0 < indoor[index*5+3] < 16 and item not in seen:
            raise ValueError(f'Untested low seat {item:04X}')


def hooks(source, verifier, expected=73):
    declarations = re.findall(r'(\w+)\.Initialize(?:ForMitm)?\((?:gameSite\()?(0x\w+)\)?,', source)
    names = {name for name, _ in declarations}
    sites = {int(address, 16) for _, address in declarations}
    if len(names) != expected or len(sites) != len(declarations) or len(sites) != len(names):
        raise ValueError('Missing or duplicate outdoor hook')
    group = re.search(r'Hook\* hooks\[\]=\{([^}]+)\}', source)
    enabled = re.findall(r'&(\w+)', group[1]) if group else []
    if set(enabled) != names or len(enabled) != len(names):
        raise ValueError('Installation and rollback list differs from declared hooks')
    profile = source.split('bool profile() {', 1)[1].split('}', 1)[0]
    runtime = dict(re.findall(r'guard\((0x\w+),(0x\w+)\)', profile))
    offline = dict(re.findall(r'(0x\w+):\s*(0x\w+)', verifier))
    for address in sites:
        key = f'0x{address:X}'
        if key not in runtime or runtime[key] != offline.get(key):
            raise ValueError(f'Missing or different instruction check at {key}')
    return sites


# Names matter. Checking only address sets misses a swapped callback or
# a hook left installed after the menu entry has been switched off.
MOVE_SITES = {
    'movingFurniture': 0x4E0768, 'pickingUpFurniture': 0x677AF8,
    'placingFurniture1': 0x76A860, 'placingFurniture2': 0x26FED4,
    'placingFurniture3': 0x4E68F0, 'lightswitchVisible': 0x326D20,
    'lightswitchFunction': 0x326B3C, 'moveFurnButton': 0x325EEC,
}


def move_hooks(source):
    body = re.split(r'\n\s*void \w+\(', source.partition('void roomSeeder(')[2], maxsplit=1)[0]
    before, _, install = body.partition('if(entry->WasJustActivated()')
    install, _, uninstall = install.partition('else if(!entry->IsActivated())')
    addresses = re.findall(r'static Address (\w+)\((0x\w+)\)', before)
    pairs = re.findall(r'(\w+)\.Initialize\((\w+)\.addr,\s*\(u32\)(\w+)\)', install)
    hooks = sorted(h for h, _, _ in pairs)
    if (len(addresses) != len(MOVE_SITES) or set(dict(addresses)) != set(MOVE_SITES)
            or sorted(name for _, name, _ in pairs) != sorted(MOVE_SITES)
            or len(set(hooks)) != len(hooks)
            or sorted(re.findall(r'(\w+)\.Enable\(\)', install)) != hooks
            or sorted(re.findall(r'(\w+)\.Disable\(\)', uninstall)) != hooks):
        raise ValueError('Move Furniture installation and rollback differ')
    for _, name, callback in pairs:
        expected = ('LightSwitchPatch' if name.startswith('lightswitch') else
                    'PATCH_MoveFurnButton' if name == 'moveFurnButton' else 'MoveFurniturePatch')
        if callback != expected:
            raise ValueError(f'Unexpected Move Furniture callback for {name}')
    return addresses


def check_move_code(code):
    # MoveFurniturePatch caches the branch destination from its first
    # invocation. Every call using that callback must target the same routine.
    for name, address in MOVE_SITES.items():
        offset = address - 0x100000
        word = int.from_bytes(code[offset:offset+4], 'little')
        if name == 'moveFurnButton':
            expected = 0xE1A05FA0
        else:
            target = 0x5B6540 if name.startswith('lightswitch') else 0x5B4254
            expected = 0xEB000000 | (((target - address - 8) // 4) & 0xFFFFFF)
        if word != expected:
            raise ValueError(f'Unexpected Move Furniture instruction at {name} ({address:#x})')


def check_vapecord(repo, sites):
    # Move Furniture is called roomSeeder in the pinned upstream checkout.
    source = (repo / 'src/features/MiscCodes.cpp').read_text(encoding='utf-8-sig')
    addresses = move_hooks(source)
    table = (repo / 'include/core/infrastructure/Addresses.hpp').read_text(encoding='utf-8-sig')
    rows = [re.findall(r'0x[0-9a-fA-F]+', line.split('//')[0]) for line in table.splitlines()]
    eur = set()
    original = set()
    for name, address in addresses:
        matches = [row for row in rows if len(row) == 8 and row[0] == address]
        if len(matches) != 1:
            raise ValueError(f'Unresolved VapeCord address row {address}')
        site = MOVE_SITES[name]
        if (int(matches[0][3], 16) != site or
                int(matches[0][2], 16) != verify.translate(site, 0, 0, 0)[0]):
            raise ValueError(f'Unexpected European address for {name}')
        eur.add(site)
        original.add(int(matches[0][2], 16))
    if len(eur) != 8 or len(addresses) != 8 or eur & sites:
        raise ValueError('Unexpected or conflicting VapeCord Move Furniture sites')
    for audio, stats in ((0, 0), (0, 40), (40, 40)):
        mapped = {verify.translate(k, 0, audio, stats)[0] for k in sites}
        if len(original) != 8 or len(mapped) != len(sites) or original & mapped:
            raise ValueError('Original EUR Move Furniture address collision')
    print('No direct overlap with eight Move Furniture patches in either EUR map')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default='g++')
    parser.add_argument('--game', type=Path, help='EUR WA 1.5 update or raw .code')
    parser.add_argument('--catalog', type=Path, help='Matching Item.bin')
    parser.add_argument('--sound', type=Path, help='Local EUR GardenSound.bcsar for tick bank checks')
    parser.add_argument('--indoor', type=Path, help='Matching ItemIndoor.bin for seat checks')
    parser.add_argument('--vapecord', type=Path, help='Pinned VapeCord source directory')
    args = parser.parse_args()
    source = (ROOT / 'plugin/Outdoor.cpp').read_text()
    verifier = (ROOT / 'tools/verify.py').read_text()
    normal = re.sub(r'#ifdef OUTDOOR_LIGHT_TRIAL\n.*?#endif\n', '', source, flags=re.S)
    sites = hooks(source, verifier, expected=74)
    if sites - hooks(normal, verifier) != {0x1908FC}:
        raise ValueError('Unexpected lighting trial hook')
    print('73 regular hooks and one lighting trial hook have matching runtime and offline guards')
    if args.vapecord:
        check_vapecord(args.vapecord, sites)
    if args.indoor and not args.catalog:
        parser.error('--indoor requires --catalog')
    if args.catalog:
        data = args.catalog.read_bytes()
        compare.validate(compare.cases(), data)
        rows = catalog.audit(data)
        details = list(catalog.checklist(data, rows))
        if args.indoor:
            indoor = args.indoor.read_bytes()
            check_seats(data, indoor)
            supports = {r[0]: indoor[5*(int(r[0], 16)-0x2000)+3]
                        for r in details if r[6] == 'support candidate'}
            with (ROOT / 'docs/support-turns.csv').open(newline='') as src:
                samples = list(csv.DictReader(src))
            if any(supports.get(r['support']) != int(r['height']) for r in samples):
                raise ValueError('Support or height differs from ItemIndoor')
            expected = {(run, tick, height) for run in (2482, 2483)
                        for tick in (566, 646) for height in set(supports.values())}
            measured = {(int(r['run']), int(r['tick']), int(r['height'])) for r in samples}
            if measured != expected or len(samples) != len(expected):
                raise ValueError('Missing or repeated support height trial')
            print(f'{len(samples)} turns across {len(set(supports.values()))} support heights verified')
        with (ROOT / 'docs/floor-catalog.csv').open(newline='') as src:
            measured = list(csv.DictReader(src))
        floor = sorted(r[0] for r in details if r[1] != 'wall')
        if ([r['item'] for r in measured] != floor
                or any(r['room idle'] != '233' or r['town idle'] not in ('235', '236') for r in measured)):
            raise ValueError('Floor trial index or timing differs from the verified catalogue')
        groups = list(catalog.representatives(details))
        players = {int(r[0], 16) for r in details if r[5] == 'music player'}
        if players != {0x2a5e, 0x2c46}.union(*catalog.STEREO_CYCLES):
            raise ValueError('Stereo trials no longer cover the music player catalog')
        kinds = {row[3] for row in details}
        # The 91 music boxes belong to a separate item category.
        for item in range(0x21e4, 0x223f):
            record = data[(item-0x2000)*30:(item-0x2000+1)*30]
            if (record[10], record[17], record[23], record[25]) != (50, 64, 0, 0x2d):
                raise ValueError(f'Unexpected music box {item:04X}')
        if kinds | {64} != set(catalog.CLASSES):
            raise ValueError('Catalog and interaction class list disagree')
        if sum(group[4] for group in groups) != sum(r[1] in ('candidate', 'large trial') for r in rows):
            raise ValueError('Representative groups lost entries')
        print(f'Catalog verified, {len(rows)} entries in {len(kinds)} classes, '
              f'{len(groups)} floor test groups')
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', ROOT / 'tools'], check=True)
    with tempfile.TemporaryDirectory(prefix='acnl-check-') as directory:
        path = Path(directory)
        if args.game:
            code = verify.extract(args.game.read_bytes())
            print(verify.verify(code))
            if args.vapecord:
                check_move_code(code)
                print('All eight Move Furniture instructions match EUR WA')
            (path / 'eur.bin').write_bytes(code)
        for source in sorted((ROOT / 'core').glob('*test.cpp')):
            exe = path / (source.stem + '.exe')
            flags = [args.compiler, '-std=c++11', '-Wall', '-Wextra', '-Werror', '-O2']
            subprocess.run([*flags, source, '-o', exe], check=True)
            inputs = [path / 'eur.bin'] if args.game and source.stem == 'preview_test' else []
            if args.catalog and source.stem == 'catalog_test':
                inputs = [args.catalog]
            if args.sound and source.stem == 'ticks_test':
                required = set()
                sound.verify(args.sound.read_bytes(), house_banks=required)
                inputs = [args.sound, *map(str, sorted(required))]
            subprocess.run([exe, *inputs], check=True)
            print(f'{source.stem} passed')
            if source.stem in ('layout_test', 'stage_test'):
                subprocess.run([*flags, '-DOUTDOOR_HARDWARE32', '-DOUTDOOR_POOL_TRIAL',
                                '-DOUTDOOR_SPARE_TRIAL', source, '-o', exe], check=True)
                subprocess.run([exe, *inputs], check=True)
                print(f'{source.stem} passed with OUTDOOR_SPARE_TRIAL')
            if source.stem == 'stage_test':
                subprocess.run([*flags, '-DOUTDOOR_HARDWARE32', '-DOUTDOOR_POOL_TRIAL',
                                source, '-o', exe], check=True)
                subprocess.run([exe], check=True)
                print('stage_test passed with OUTDOOR_POOL_TRIAL')
            if source.stem in ('layout_test', 'stage_test', 'preview_test', 'module_test'):
                for profile in ('OUTDOOR_CAPACITY_TRIAL', 'OUTDOOR_HARDWARE32'):
                    subprocess.run([*flags, f'-D{profile}=1', source, '-o', exe], check=True)
                    subprocess.run([exe, *inputs], check=True)
                    print(f'{source.stem} passed with {profile}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
