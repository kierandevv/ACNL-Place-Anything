"""Audit private EUR WA selector captures against the local game messages."""
import argparse
from pathlib import Path
from struct import Struct

from compare_eject import read
from compare_scroll import compare

NAME = Struct('<4I96s')
CAPTION = Struct('<4I384s')
PAIR = Struct('<II')
# Console language ID -> European string table member.
LANGUAGES = {1: 0, 2: 2, 3: 4, 4: 3, 5: 1}
LABELS = (116, 86, 78, 87, 277, 278, 279, 281, 282, 429, 430)
WIDTH = (186, 88, 110, 110, 274, 274, 274, 106, 106, 274, 274)


def messages(path, language):
    data = path.read_bytes()
    offset, length = PAIR.unpack_from(data, 8*LANGUAGES[language])
    block = data[offset:offset+length]
    if len(block) != length or block[:8] != b'MsgStdBn':
        raise ValueError(f'Invalid European message member in {path}')
    start = block.index(b'TXT2') + 16
    count = int.from_bytes(block[start:start+4], 'little')

    def lookup(index):
        if not 0 <= index < count-1:
            raise ValueError(f'Invalid message index {index}')
        left, right = PAIR.unpack_from(block, start+4+index*4)
        if not 0 < left < right <= len(block)-start:
            raise ValueError(f'Invalid string range for {index}')
        return block[start+left:start+right].decode('utf-16le').rstrip('\0')
    return lookup


def question(template, title, female):
    # Independent reference for the three forms of markup in EUR entry 280.
    for color in ('\2', '\uffff'):
        template = template.replace('\x0e\0\3\2'+color, '')
    gender = '\x0e\x0e\6'
    if gender in template:
        left, code = template.split(gender)
        length = ord(code[0])//2
        first = ord(code[1])//2
        choice = code[3+first:1+length] if female else code[2:2+first]
        template = left + choice + code[length+1:]
    result = template.replace('\x0e\x11\3\2\0', title)
    if '\x0e' in result or title not in result:
        raise ValueError('Unknown title template')
    return result


def verify_field(raw, length, expected, width, limit, label):
    if not 0 < length < len(raw) or raw[:length].decode() != expected:
        raise ValueError(f'{label} text mismatch')
    if not 0 < width <= limit*100 or expected.count('\n') > 3:
        raise ValueError(f'{label} exceeds display bounds')


def audit(folder, strings, language, run):
    items = messages(strings/'STR_Item_name.umsbt', language)
    ui = messages(strings/'SYS_2D_UI.umsbt', language)
    names = list(NAME.iter_unpack((folder/f'Names{run}.bin').read_bytes()))
    captions = list(CAPTION.iter_unpack((folder/f'Captions{run}.bin').read_bytes()))
    if len(names) != 91 or len(captions) != len(LABELS)+182:
        raise ValueError(f'Incomplete capture in {folder}')
    titles = []
    for index, (lang, song, width, length, raw) in enumerate(names):
        if lang != language or index != song:
            raise ValueError(f'Wrong language or song at {index}')
        title = items(299+index)[6:]
        verify_field(raw, length, title, width, 191, f'Track {index}')
        titles.append(title)
    for idx, (number, field, width, length, raw) in enumerate(captions):
        if idx < len(LABELS):
            expected, limit, ident = ui(LABELS[idx]), WIDTH[idx], LABELS[idx]
        else:
            female, song = divmod(idx-len(LABELS), 91)
            expected, limit, ident = question(ui(280), titles[song], female), 274, 280
        if number != idx or ident != field:
            raise ValueError(f'Wrong UI entry at {idx}')
        verify_field(raw, length, expected, width, limit, f'Caption {idx}')
    print(f'Language {language} checked 91 titles, 11 labels and 182 questions. '
          f'Max widths {max(x[2] for x in names)/100:g} and {max(x[2] for x in captions)/100:g}px')
    return max(names, key=lambda r: r[2])[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('strings', type=Path, help='Local European Script/Str directory')
    parser.add_argument('profiles', nargs=4, type=Path, help='A B C D Vapecord folders')
    args = parser.parse_args()
    for n, folder, language in zip('ABCD', args.profiles, (2, 3, 4, 5)):
        widest = audit(folder, args.strings, language, 811)
        raw = (folder/'Names811.bin').read_bytes()
        for run in (802, 803):
            if (folder/f'Names{run}.bin').read_bytes() != raw:
                raise ValueError(f'Name mismatch in R{run} {n}')
        for indoor, outdoor in ((803, 806), (805, 807), (803, 811)):
            house, town = [read(folder/f'Pa{r}.bin', 960) for r in (indoor, outdoor)]
            compare(house, town, indoor, n)
            if town[600][4:6] != (0, 7) or town[920][14] != 6:
                raise ValueError(f'Playback or close failed in R{outdoor} {n}')
        house, town = [read(folder/f'Pa{r}.bin', 960) for r in (814, 813)]
        compare(house, town, 814, n)
        if (town[600][4:6] != (widest, 7) or town[778][2] != 0x7ffe
                or town[779][2] != 0x212b+widest or any(town[779][8:11])
                or town[785][5] or town[859][14] != 6):
            raise ValueError(f'Unexpected last-disc removal in {n}')
    audit(args.profiles[0], args.strings, 1, 812)


if __name__ == '__main__':
    main()
