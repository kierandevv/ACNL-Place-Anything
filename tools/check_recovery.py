"""Compare pocket and dresser records in two local EUR WA garden_plus.dat copies."""
import argparse
from pathlib import Path
import struct


def crc32c(data):
    value = 0xffffffff
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0x82f63b78 if value & 1 else 0)
    return value ^ 0xffffffff


def inventories(data):
    if len(data) != 0x89b00:
        raise ValueError('Unexpected garden_plus.dat size')
    result = {}
    for index in range(4):
        base = 0xa0 + index * 0xa480
        for offset, size in ((0, 0x6b84), (0x6b88, 0x38f4)):
            start = base + offset
            checksum, = struct.unpack_from('<I', data, start)
            if crc32c(data[start+4:start+4+size]) != checksum:
                raise ValueError(f'Player {index+1} checksum failed at {start:#x}')
        for name, offset, size in (('pockets', 0x6bd0, 0x50), ('dresser', 0x92f0, 720)):
            result[f'Player {index+1} {name}'] = data[base+offset:base+offset+size]
    return result


def compare(before, after):
    if before == after:
        raise ValueError('Identical files cannot demonstrate a new save')
    original = inventories(before)
    current = inventories(after)
    changed = [key for key in original if original[key] != current[key]]
    if changed:
        raise ValueError('Changed inventory regions — ' + ', '.join(changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    args = parser.parse_args()
    try:
        compare(args.before.read_bytes(), args.after.read_bytes())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print('Eight player checksums per file passed. All four pocket and dresser records match.')


if __name__ == '__main__':
    main()
