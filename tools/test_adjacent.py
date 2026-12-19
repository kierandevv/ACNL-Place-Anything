import struct
import unittest

from check_adjacent import actors


class Adjacent(unittest.TestCase):
    def test_parent_slot_and_rotation(self):
        row = [0]*64
        row[60] = 2
        row[24:30] = struct.unpack('<6I', struct.pack('<II3fI', 0x29f0, 0, 1312, 112, 960, 0x3ffff))
        row[30:36] = struct.unpack('<6I', struct.pack('<II3fI', 0x2bf4, 32768, 1296, 136, 944, 0x40003))
        actors(row, 0, {0, 2}, native=True)
        for i, word in ((35, 0x40002), (31, 0), (60, 1)):
            broken = row.copy()
            broken[i] = word
            with self.assertRaises(ValueError):
                actors(broken, 0, {0, 2}, native=True)
