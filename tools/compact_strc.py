"""Build a separate static Strc overlay without trailing zero padding."""
import argparse
from pathlib import Path
import struct


def compact(data):
    """Retain the complete CGFX payload. Unknown formats pass through."""
    if len(data) < 20 or data[:6] != b'CGFX\xff\xfe':
        return data
    header, size, sections = struct.unpack_from('<H4xII', data, 6)
    if header != 20 or sections != 2 or size >= len(data):
        return data
    pos = header
    for tag in (b'DATA', b'IMAG'):
        if pos + 8 > size or data[pos:pos+4] != tag:
            return data
        length, = struct.unpack_from('<I', data, pos+4)
        if length < 8 or length > size - pos:
            return data
        pos += length
    if pos != size or any(data[size:]):
        return data
    return data[:size]


def build(source, destination):
    source = source.resolve(strict=True)
    destination = destination.resolve()
    if not source.is_dir() or source in destination.parents or destination == source:
        raise ValueError('Use a separate destination outside the source directory')
    if not (source / 'fobj').is_dir():
        raise ValueError('Expected a Strc directory containing fobj')
    destination.mkdir(parents=True, exist_ok=False)
    total = changed = saved = 0
    for path in sorted(source.rglob('*')):
        if path.is_symlink() or not path.resolve().is_relative_to(source):
            raise ValueError('Linked paths are unsupported')
        if not path.is_file():
            continue
        data = path.read_bytes()
        result = compact(data) if path.suffix.lower() == '.bcres' else data
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write(result)
        if target.read_bytes() != result:
            raise OSError(f'Copy verification failed for {target.name}')
        total += 1
        changed += len(data) != len(result)
        saved += len(data) - len(result)
    return total, changed, saved


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        total, changed, saved = build(args.source, args.destination)
        print(f'{total} files copied, {changed} compacted, {saved:,} padding bytes removed')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
