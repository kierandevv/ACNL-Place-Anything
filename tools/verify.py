"""Validate a local EUR WA 1.5 ExeFS .code or Azahar update. Never writes game data."""
import argparse
import hashlib
import struct
from pathlib import Path

SHA256 = 'b8093e0e6f13c6b37e7c42f6daf50b4d385e63e12e3c6ef1fb3a0de9684a59cc'


def extract(data):
    if data[0x100:0x104] != b'NCCH':
        return data
    start = struct.unpack_from('<I', data, 0x1A0)[0] * 512
    for i in range(10):
        name, offset, size = struct.unpack_from('<8sII', data, start + 16*i)
        if name.rstrip(b'\0') == b'.code':
            begin = start + 512 + offset
            return data[begin:begin+size]
    raise ValueError('Expected a readable ExeFS .code entry')


def verify(code):
    digest = hashlib.sha256(code).hexdigest()
    if digest != SHA256:
        raise ValueError(f'Unsupported .code SHA-256 {digest}')
    def words(address, count=1):
        return struct.unpack_from(f'<{count}I', code, address-0x100000)
    for address, value in {
        0x19C07C: 0xEB034A03, 0x19C490: 0xEB112001, 0x19ADE0: 0xE92D4070,
        0x19EE88: 0xE350002A, 0x19AE0C: 0xEB1624A1, 0x84A3DC: 0x19CC34,
        0x8166C4: 0xE92D47F0, 0x19C09C: 0xE3A02016, 0x19C0C4: 0xE3A02031,
        0x19C0AC: 0xE3A0002A, 0x68FFC4: 0xE92D40F8, 0x68FFD0: 0xE5907004, 0x690070: 0xEBFBAD25,
        0x690078: 0x94F31C, 0x690564: 0x98AF24, 0x4E9720: 0x9C7A14,
        0x2F73B8: 0x957338, 0x693840: 0xE2804E41, 0x693838: 0xE92D40F0,
    }.items():
        if words(address)[0] != value:
            raise ValueError(f'Profile mismatch at {address:#x}')
    sizes = words(0x846E3C, 40)
    block = (max(sizes)+31) & ~31
    village, _, _, home = words(0x88919C, 4)
    if (block, village, home) != (2944, 38, 48):
        raise ValueError('Unexpected stage or work pool layout')
    return f'EUR WA 1.5 | town {village}, house {home}, block {block} B, town pool {block*village} B'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    try:
        print(verify(extract(parser.parse_args().file.read_bytes())))
    except (OSError, ValueError, struct.error) as error:
        parser.error(str(error))
