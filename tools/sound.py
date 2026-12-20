"""Check the EUR sound archive layout locally without exporting any audio."""
import argparse
import hashlib
from pathlib import Path
import struct

SHA256 = '985371339649cb9d43bd6b9a6f40ae1be04c0e213be78b020be9da538f80d6b5'


def verify(data, *, house_banks=None):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Unrecognized GardenSound.bcsar revision')

    def word(offset):
        return struct.unpack_from('<I', data, offset)[0]

    def entry(table, index):
        if index >= word(table):
            raise ValueError('Index outside sound table')
        return table + word(table + 8 + index * 8)

    def info(kind, index):
        base = word(36) + 8
        return entry(base + word(base + 4 + kind * 8), index)

    def offset(file_id):
        return word(48) + 8 + word(info(6, file_id) + 16)

    def group_files(index):
        group = offset(word(info(4, index)))
        if data[group:group+4] != b'CGRP':
            raise ValueError('Expected a native group')
        table = group + word(group + 24) + 8
        return {word(entry(table, i)) for i in range(word(table))}

    player = 0x04000008
    loops = (0x7ae, 0x82a, 0x9bd)
    if word(info(5, 8)) != 3 or any(word(info(0, cue)+4) != player for cue in loops):
        raise ValueError('Unexpected shared furniture loop player')

    village, house, extension = map(group_files, (1, 5, 6))
    pos = offset(504)
    for song in range(91):
        entry_id = word(info(0, 0x32a + song))
        if (entry_id != 504 + song or entry_id not in house or offset(entry_id) != pos
                or data[pos:pos+4] != b'CSEQ' or word(pos+12) != word(info(6, entry_id)+20)):
            raise ValueError(f'Unexpected music box sequence {song}')
        pos += word(pos+12)
    if word(info(2, 0x67)) != 1456 or 1456 not in house or pos-offset(504) != 0x27e60:
        raise ValueError('Unexpected music box bank or command size')
    sequences = set()
    for sound, expected in ((0x886, 626), (0x945, 627), (0x966, 629)):
        file_id = word(info(0, sound))
        start = offset(file_id)
        if file_id != expected or data[start:start+4] != b'CSEQ':
            raise ValueError('Unexpected shared sequence')
        sequences.add(file_id)
    if not sequences <= house or sequences & (village | extension):
        raise ValueError('Unexpected furniture sequence membership')
    # Some CSEQ entries use two banks. Follow the whole reference table,
    # including banks with no standalone file offset in the archive.
    base = word(36) + 8
    common = group_files(0) | village | extension
    if (597 not in house or 1458 not in house or 1457 not in common or
            offset(597) != 0x68e0e0 or word(info(6, 597)+20) != 0x840):
        raise ValueError('Unexpected selector sequence or banks')
    for cue in range(0x4f7, 0x502):
        sound = info(0, cue)
        detail = sound + word(sound+16)
        table = detail + word(detail+4)
        banks = [word(info(2, word(table+4+4*j) & 0xffffff)) for j in range(word(table))]
        expected = [1457, 1458] if cue in (0x4f7, 0x4f8, 0x4fc) else [1457]
        if word(sound) != 597 or banks != expected:
            raise ValueError(f'Unexpected selector cue {cue:04X}')
    required = set()
    cues = references = 0
    for index in range(word(base + word(base+4))):
        sound = info(0, index)
        if word(sound) not in sequences:
            continue
        cues += 1
        detail = sound + word(sound+16)
        if word(sound+12) != 0x2203 or word(detail+4) != 24:
            raise ValueError('Unexpected sequence bank table')
        table = detail + word(detail+4)
        for j in range(word(table)):
            references += 1
            bank_id = word(table+4+4*j)
            if bank_id >> 24 != 3:
                raise ValueError('Invalid bank reference')
            file_id = word(info(2, bank_id & 0xffffff))
            if file_id in common:
                continue
            if file_id in house:
                required.add(file_id)
            elif data[offset(file_id):offset(file_id)+4] != b'CBNK':
                raise ValueError(f'Unresolved bank file {file_id} for cue {index:04X}')
    if (cues, references, len(required)) != (562, 575, 18):
        raise ValueError('Unexpected shared furniture bank coverage')
    if house_banks is not None:
        house_banks.update(required | {1458})
    if word(info(2, 0x115)) not in extension:
        raise ValueError('Unexpected conga bank')
    return sum(word(info(6, seq) + 20) for seq in sequences)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    try:
        size = verify(parser.parse_args().archive.read_bytes())
        print(f'Validated the conga bank and three shared sequences ({size:,} bytes)')
    except (OSError, ValueError) as error:
        parser.error(str(error))
