"""Small synthetic checks for the movement audio comparator."""
import unittest

from compare_special_moves import EXPECTED, verify
from struct import pack, unpack


class MovementTests(unittest.TestCase):
    def setUp(self):
        self.item = 0x3030
        self.rows = [[0]*16 for _ in range(600)]
        for i, r in enumerate(self.rows):
            r[0] = self.item
            r[5] = int(i < 138 or i >= 521)
            r[6] = 0x10009d6
            r[9] = int(138 <= i < 528)
            z = 304 if 377 <= i < 442 else 336
            r[11] = unpack('<I', pack('<f', z))[0]
            r[13] = 4 if 354 <= i < 377 else 5 if 419 <= i < 442 else 2
        self.rows[521][13] = 6
        self.rows[354][7] = self.rows[419][8] = EXPECTED[self.item]

    def test_handles(self):
        verify(self.rows, self.item)
        self.rows[355][8] = EXPECTED[self.item]
        verify(self.rows, self.item)

    def test_double_cue(self):
        self.rows[354][8] = EXPECTED[self.item]
        with self.assertRaisesRegex(ValueError, 'cue starts'):
            verify(self.rows, self.item)

    def test_wrong_sound(self):
        self.rows[419][8] = 0x10007d8
        with self.assertRaisesRegex(ValueError, 'cue starts'):
            verify(self.rows, self.item)

    def test_pickup(self):
        self.rows[599][5] = 0
        with self.assertRaisesRegex(ValueError, 'transfer'):
            verify(self.rows, self.item)
