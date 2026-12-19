"""Small synthetic checks for the movement audio comparator."""
import unittest

from compare_special_moves import EXPECTED, compare_motion, handle_length, verify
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

    def test_reverse_liner(self):
        for i, row in enumerate(self.rows):
            row[10] = unpack('<I', pack('<f', 272 if 377 <= i < 442 else 240))[0]
        self.rows[354][7] = 0x10008a8
        self.rows[419][8] = 0x10007d8
        verify(self.rows, self.item, 0x10008a8, pull_cue=0x10007d8, axis=10, step=32)
        with self.assertRaisesRegex(ValueError, 'travel'):
            verify(self.rows, self.item, 0x10008a8, pull_cue=0x10007d8, axis=10)
        with self.assertRaisesRegex(ValueError, 'cue starts'):
            verify(self.rows, self.item, 0x10007d8, pull_cue=0x10008a8, axis=10, step=32)

    def test_double_cue(self):
        self.rows[354][8] = EXPECTED[self.item]
        with self.assertRaisesRegex(ValueError, 'cue starts'):
            verify(self.rows, self.item)

    def test_handle_moves_between_slots(self):
        self.rows[355][8] = EXPECTED[self.item]
        self.assertEqual(handle_length(self.rows, self.item, 354, 419), 2)
        with self.assertRaisesRegex(ValueError, 'unfinished'):
            handle_length(self.rows, self.item, 354, 356)
        with self.assertRaisesRegex(ValueError, 'missing'):
            handle_length(self.rows, self.item, 356, 419)

    def test_release_and_pickup(self):
        town = [row.copy() for row in self.rows]
        for row in town:
            row[9] *= 2  # actor addresses are local to each scene
        compare_motion(self.rows, town, self.item)
        for tick, field, value, reason in (
                (465, 15, 1, 'input'), (521, 3, 28, 'grip'), (369, 6, 0x10009d7, 'companion'),
                (527, 11, 0, 'trajectory'), (528, 9, 2, 'continuity'),
                (510, 9, 3, 'continuity'), (599, 4, 1, 'grip')):
            with self.subTest(tick=tick):
                old = town[tick][field]
                town[tick][field] = value
                with self.assertRaisesRegex(ValueError, reason):
                    compare_motion(self.rows, town, self.item)
                town[tick][field] = old

    def test_wrong_sound(self):
        self.rows[419][8] = 0x10007d8
        with self.assertRaisesRegex(ValueError, 'cue starts'):
            verify(self.rows, self.item)

    def test_pickup(self):
        self.rows[599][5] = 0
        with self.assertRaisesRegex(ValueError, 'transfer'):
            verify(self.rows, self.item)
