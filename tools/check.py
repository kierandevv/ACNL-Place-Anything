"""Build and run host tests. Optional inputs are read-only and stay local."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import catalog
import compare
import verify

ROOT = Path(__file__).resolve().parents[1]


def hooks(source, verifier):
    declarations = re.findall(r'(\w+)\.Initialize(?:ForMitm)?\((0x\w+),', source)
    names = {name for name, _ in declarations}
    sites = {int(address, 16) for _, address in declarations}
    if len(names) != 33 or len(sites) != len(declarations) or len(sites) != len(names):
        raise ValueError('Missing or duplicate outdoor hook')
    group = re.search(r'Hook\* hooks\[\]=\{([^}]+)\}', source)
    enabled = re.findall(r'&(\w+)', group[1]) if group else []
    if set(enabled) != names or len(enabled) != len(names):
        raise ValueError('Installation and rollback list differs from declared hooks')
    profile = source.split('bool profile() {', 1)[1].split('}', 1)[0]
    runtime = dict(re.findall(r'matches\((0x\w+),(0x\w+)\)', profile))
    offline = dict(re.findall(r'(0x\w+):\s*(0x\w+)', verifier))
    for address in sites:
        key = f'0x{address:X}'
        if key not in runtime or runtime[key] != offline.get(key):
            raise ValueError(f'Missing or different instruction check at {key}')
    return sites


def check_vapecord(repo, sites):
    # Move Furniture is called roomSeeder in the pinned upstream checkout.
    source = (repo / 'src/features/MiscCodes.cpp').read_text(encoding='utf-8-sig')
    body = source.split('void roomSeeder(', 1)[1].split('if(entry->WasJustActivated()', 1)[0]
    addresses = re.findall(r'static Address \w+\((0x\w+)\)', body)
    table = (repo / 'include/core/infrastructure/Addresses.hpp').read_text(encoding='utf-8-sig')
    rows = [re.findall(r'0x[0-9a-fA-F]+', line.split('//')[0]) for line in table.splitlines()]
    eur = set()
    for address in addresses:
        matches = [row for row in rows if len(row) == 8 and row[0] == address]
        if len(matches) != 1:
            raise ValueError(f'Unresolved VapeCord address row {address}')
        eur.add(int(matches[0][3], 16))
    if len(eur) != 8 or len(addresses) != 8 or eur & sites:
        raise ValueError('Unexpected or conflicting VapeCord Move Furniture sites')
    print('No direct address overlap with the eight EUR WA Move Furniture patches')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default='g++')
    parser.add_argument('--game', type=Path, help='EUR WA 1.5 update or raw .code')
    parser.add_argument('--catalog', type=Path, help='Matching Item.bin')
    parser.add_argument('--vapecord', type=Path, help='Pinned VapeCord source directory')
    args = parser.parse_args()
    sites = hooks((ROOT / 'plugin/Outdoor.cpp').read_text(), (ROOT / 'tools/verify.py').read_text())
    print(f'{len(sites)} hooks have matching runtime and offline guards')
    if args.vapecord:
        check_vapecord(args.vapecord, sites)
    if args.catalog:
        data = args.catalog.read_bytes()
        compare.validate(compare.cases(), data)
        rows = catalog.audit(data)
        details = list(catalog.checklist(data, rows))
        groups = list(catalog.representatives(details))
        kinds = {row[3] for row in details}
        if kinds != set(catalog.CLASSES):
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
            (path / 'eur.bin').write_bytes(code)
        for source in sorted((ROOT / 'core').glob('*test.cpp')):
            exe = path / (source.stem + '.exe')
            subprocess.run([args.compiler, '-std=c++11', '-Wall', '-Wextra', '-Werror',
                            '-O2', source, '-o', exe], check=True)
            inputs = [path / 'eur.bin'] if args.game and source.stem == 'preview_test' else []
            subprocess.run([exe, *inputs], check=True)
            print(f'{source.stem} passed')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
