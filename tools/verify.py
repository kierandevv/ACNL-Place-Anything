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
        0x611968: 0xEBF39695,
        0x609088: 0xE92D4010, 0x60908C: 0xEB084C3B,
        0x609090: 0xE8BD8010, 0x81C180: 0xE280101C,
        0x4E7A14: 0xE92D40F0,
        0x4E7A50: 0x0A000029,
        0x10C4B4: 0x4605B530,
        0x10C4EC: 0x00140000,
        0x10C504: 0x00952C44,
        0x343084: 0xEBFF5174,
        0x3430BC: 0xEBFF5166,
        0x31765C: 0xE92D41F0,
        0x611854: 0xE59F02E0,
        0x342EF8: 0xEB09003B,
        0x1A010C: 0xEB056E6D,
        0x1A0114: 0xE2866EBD,
        0x1A01D4: 0xEB033688,
        0x26DBFC: 0xE92D4070,
        0x6CC8D0: 0xE35400B4,
        0x691228: 0xEBF96CDA,
        0x68CF20: 0xE92D4FF0,
        0x68D474: 0xE5C6191C,
        0x68D48C: 0xE5C6891F,
        0x570420: 0xE92D4070,
        0x57046C: 0x15C545F8,
        0x83E61C: 0x00571044,
        0x83E684: 0x0056FD70,
        0x5710AC: 0x00000608,
        0x56FF44: 0xE1C522BE,
        0x6C82C8: 0xEBFC1661,
        0x6C57C0: 0xE92D4030,
        0x83E624: 0x005715FC,
        0x83E68C: 0x00570EF8,
        0x57251C: 0xE58415FC,
        0x570FB4: 0xE5882014,
        0x570FC4: 0xE588101C,
        0x67BA58: 0xEB00378B,
        0x5C4E40: 0xE92D40F8,
        0x5C4EA0: 0xEB02E6A8,
        0x67E998: 0xE3A01079,
        0x768CE4: 0xE92D4070,
        0x768D2C: 0xD3A00010,
        0x66A720: 0x94DF14,
        0x67BA50: 0xE1A01007,
        0x68988C: 0xE92D4FF0,
        0x4E7A74: 0xE590C098,
        0x677D5C: 0xEBFFA1FE,
        0x677D54: 0xE58D4004,
        0x69160C: 0xEBFA3964,
        0x51FBA4: 0xE92D4010,
        0x51FBF0: 0xE5C0100F,
        0x691280: 0xEBFCC717,
        0x691294: 0xE1D012BE,
        0x691298: 0xE2802014,
        0x6920BC: 0xEBF213BA,
        0x571D44: 0xE2840B01,
        0x571D48: 0xE2800F79,
        0x571C50: 0xE2811FE5,
        0x571D50: 0xEB047BE8,
        0x690D10: 0xE2830E41,
        0x690D14: 0xEA000A2C,
        0x69362C: 0xE5C4002C,
        0x693658: 0xED842A01,
        0x6936D8: 0xEDC40A07,
        0x865570: 0x14,
        0x85F168: 0x41800000,
        0x570578: 0xEBFDF586, 0x570574: 0xE2840F6D, 0x52D988: 0xE92D4030,
        0x52D99C: 0xEBFFFFCF, 0x52D954: 0xEB08BE06, 0x573E7C: 0xEB054742,
        0x100048: 0x2437B530, 0x100050: 0xA10A03E4, 0x1000BC: 0x215800,
        0x11D6B4: 0x3CD800, 0x952CB4: 0, 0x952CA8: 0,
        0x6A4C84: 0xEBFB1606, 0x6A4C68: 0xE5972004, 0x56A2F8: 0xE58420CC,
        0x7F1FC4: 0xE59FC03C, 0x956404: 0x7F1FA0, 0x5206A0: 0xE12FFF33,
        0x7F2008: 0x7B1C68, 0x7B1C78: 0xE1A04000,
        0x6A4944: 0xEBFC3FA9, 0x6A4948: 0xE5908010, 0x5B4778: 0xEBFFFCA9,
        0x690268: 0xEBFC98AE, 0x68FA38: 0xEB0057C1, 0x95735C: 0x88A508,
        0x88B534: 0x95B690, 0x88B538: 1, 0x95B690: 0x928590, 0x928590: 0x727446,
        0x88B524: 0x90000, 0x88B528: 0xAC2AC0, 0x690588: 96000,
        0x19C07C: 0xEB034A03, 0x19C490: 0xEB112001, 0x19ADE0: 0xE92D4070,
        0x19EE88: 0xE350002A, 0x19AE0C: 0xEB1624A1, 0x84A3DC: 0x19CC34,
        0x8166C4: 0xE92D47F0, 0x19C09C: 0xE3A02016, 0x19C0C4: 0xE3A02031,
        0x19C0AC: 0xE3A0002A, 0x68FFC4: 0xE92D40F8, 0x68FFD0: 0xE5907004, 0x690070: 0xEBFBAD25,
        0x690078: 0x94F31C, 0x690564: 0x98AF24, 0x4E9720: 0x9C7A14,
        0x2F73B8: 0x957338, 0x693840: 0xE2804E41, 0x693838: 0xE92D40F0,
    }.items():
        if words(address)[0] != value:
            raise ValueError(f'Profile mismatch at {address:#x}')
    if words(0x88A508,5) != (2,0x88B3F0,0,0x88B400,0) or words(0x88B3F0,4) != (
            0x10002,0x95A8F4,0xF0000,0xAC2888):
        raise ValueError('Unexpected village stage layout')
    counts = tuple(words(address+16)[0] & 255 for address in words(0x952A08, 5))
    if counts != (1, 2, 4, 6, 9):
        raise ValueError('Unexpected furniture footprints')
    sizes = words(0x846E3C, 40)
    block = (max(sizes)+31) & ~31
    village, _, _, home = words(0x88919C, 4)
    if (block, village, home) != (2944, 38, 48):
        raise ValueError('Unexpected stage or work pool layout')
    return f'EUR WA 1.5 | town {village}, house {home}, block {block} B, preview work pool {block*3} B'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    try:
        print(verify(extract(parser.parse_args().file.read_bytes())))
    except (OSError, ValueError, struct.error) as error:
        parser.error(str(error))
