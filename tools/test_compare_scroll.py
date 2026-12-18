"""Guard the scene comparison against false matches."""
import unittest

from compare_scroll import compare, duplicate


class ScrollTest(unittest.TestCase):
    def setUp(self):
        self.house = [[0]*16 for _ in range(1000)]
        for i, row in enumerate(self.house):
            row[0] = 0x2c46
            row[1] = i
            row[4] = 0xffffffff
            row[8] = 9
            if 436 <= i < 926:
                row[4] = 0
                row[13] = int(i > 436)
                row[5] = 7 if i >= 453 else row[13]
        self.town = [row[:] for row in self.house]
        for row in self.town[436:926]:
            row[4] = 3

    def test_random_choice_is_bounded(self):
        compare(self.house, self.town, 724, 'B')
        for invalid in (1, 91, 0xffffffff):
            for row in self.town[436:926]:
                row[4] = invalid
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                compare(self.house, self.town, 724, 'B')

    def test_boundary_and_timing(self):
        for tick, field in [(435, 4), (436, 13), (437, 5), (450, 4),
                            (453, 7), (460, 8), (926, 4), (970, 14)]:
            with self.subTest(tick=tick, field=field):
                self.town[tick][field] ^= 1
                with self.assertRaises(ValueError):
                    compare(self.house, self.town, 724, 'B')
                self.town[tick][field] ^= 1

    def test_duplicate_waits_for_release(self):
        row = [0]*16
        row[2], row[8] = 0x212b, 9
        duplicate(row, 1660, 763, 'A')
        row[3] = 11
        duplicate(row, 1661, 763, 'A')
        with self.assertRaisesRegex(ValueError, 'picker'):
            duplicate(row, 1660, 763, 'A')
        with self.assertRaisesRegex(ValueError, 'picker'):
            duplicate(row, 1661, 763, 'D')
        row[2] = 0x7ffe
        with self.assertRaisesRegex(ValueError, 'disc'):
            duplicate(row, 1661, 763, 'A')

    def test_no_random_exception_for_other_runs(self):
        with self.assertRaisesRegex(ValueError, 'Song differs'):
            compare(self.house, self.town, 729, 'B')
