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
    0x29EF: 'ranch chair | front sit, stand and pickup',
    0x2A24: 'green chair | front sit, stand and pickup',
    0x2A28: 'green lamp | switch state changed, illumination unverified',
    0x2BA3: 'paper tiger | repeated animation and pickup',
    0x2BC7: 'pine chair | front sit, stand, turns, push and pickup',
    0x2C81: 'common bed | lie down, stand, pickup at either end, overlap blocked',
    0x2C7B: 'fan | stopped and restarted',
    0x2F28: 'desktop TV | scheduled picture, push, pull and pickup',
}


def gate(kind, mounting, shape, item=0):
    # EUR .code 748374 and 7481CC, followed by Outdoor.cpp eligible().
    if not 0 < kind < 0x56:
        return 'invalid'
    if mounting >> 4 in (4, 5):
        return 'wall'
    if item == 0x2C81 and (shape & 15) == 1:
        return 'two-cell trial'
    return 'large' if shape & 15 else 'candidate'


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    parser.add_argument('--csv', action='store_true', help='Write the checklist to stdout')
    args = parser.parse_args()
    try:
        rows = audit(args.table.read_bytes())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.csv:
        out = csv.writer(sys.stdout, lineterminator='\n')
        out.writerow(('item_hex', 'placement_gate', 'eur_wa_azahar_observation'))
        out.writerows(rows)
    else:
        print(f'{len(rows)} furniture IDs, {len(OBSERVED)} with recorded observations')
        for status, count in sorted(Counter(row[1] for row in rows).items()):
            print(f'{status}: {count}')


if __name__ == '__main__':
    main()
