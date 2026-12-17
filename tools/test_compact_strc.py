"""Synthetic CGFX containers only."""
import struct
from pathlib import Path
import tempfile
import unittest

from compact_strc import build, compact


def container():
    data = struct.pack('<4sHHIII', b'CGFX', 0xfeff, 20, 0x5000000, 48, 2)
    return data + struct.pack('<4sI4s4sI8s', b'DATA', 12, b'info', b'IMAG', 16, b'pixels')


class StrcTests(unittest.TestCase):
    def test_preserves_zeroes_within_image(self):
        raw = container()
        self.assertEqual(compact(raw + bytes(512)), raw)
        self.assertEqual(compact(raw), raw)
        self.assertEqual(compact(raw + bytes(512) + b'x'), raw + bytes(512) + b'x')

    def test_invalid_header_or_section_is_unchanged(self):
        raw = container() + bytes(32)
        for index in (0, 4, 6, 12, 16, 20, 24, 32, 36):
            damaged = bytearray(raw)
            damaged[index] ^= 1
            self.assertEqual(compact(damaged), damaged)
        for i in range(48):
            self.assertEqual(compact(raw[:i]), raw[:i])

    def test_separate_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = Path(folder)/'Strc', Path(folder)/'copy'
            (source/'fobj').mkdir(parents=True)
            raw = container() + bytes(100)
            (source/'fobj/a.bcres').write_bytes(raw)
            (source/'keep.bin').write_bytes(raw)
            self.assertEqual(build(source, output), (2, 1, 100))
            self.assertEqual((source/'fobj/a.bcres').read_bytes(), raw)
            self.assertEqual((output/'fobj/a.bcres').read_bytes(), container())
            self.assertEqual((output/'keep.bin').read_bytes(), raw)
            with self.assertRaises(FileExistsError):
                build(source, output)
            with self.assertRaises(ValueError):
                build(source, source/'child')
