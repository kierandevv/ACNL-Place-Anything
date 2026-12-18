"""Guard the scene comparison against false matches."""
import unittest

from compare_scroll import compare, duplicate, duplicate_entry, removal_timing, warning_timing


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

    def test_warning_boundary(self):
        for run, profile, misses in ((769, 'A', 2), (770, 'A', 1), (769, 'D', 3)):
            rows = [[0]*16 for _ in range(2580)]
            for trial in range(8):
                base = 560 + 240*trial
                for row in (rows[base], rows[base+144]):
                    row[5], row[11], row[14] = 7, int(profile == 'A'), 15
                rows[base+144][4] = int(trial >= misses)
            warning_timing(rows, run, profile)
            for k in (misses-1, misses):
                rows[704+240*k][4] ^= 1
                with self.assertRaisesRegex(ValueError, 'response'):
                    warning_timing(rows, run, profile)
                rows[704+240*k][4] ^= 1

    def test_accepted_and_ignored_removal(self):
        rows = [[0]*16 for _ in range(1000)]
        for row in rows:
            row[2], row[8] = 0x7ffe, 1
        removal_timing(rows, 775, 'B')
        with self.assertRaisesRegex(ValueError, 'disc'):
            removal_timing(rows, 775, 'D')
        for t in range(606, 1000):
            rows[t][2], rows[t][8] = 0x212b, 0
        with self.assertRaisesRegex(ValueError, 'track'):
            removal_timing(rows, 775, 'D')
        rows[900][4] = 1
        removal_timing(rows, 775, 'D')
        for field in (2, 8):
            rows[606][field] ^= 1
            with self.assertRaisesRegex(ValueError, 'disc'):
                removal_timing(rows, 775, 'D')
            rows[606][field] ^= 1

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

    def test_duplicate_entry_cutoff(self):
        rows = [[0]*16 for _ in range(1860)]
        for t, row in enumerate(rows):
            row[2], row[8], row[4] = 0x212b, 9, 3
            row[3] = 11 if t < 1296 else 0
        duplicate_entry(rows, 792, 'C')
        for t in range(1308, 1521):
            rows[t][3] = 11
        rows[1750][4] = 0
        duplicate_entry(rows, 793, 'B')
        with self.assertRaisesRegex(ValueError, 'picker'):
            duplicate_entry(rows, 792, 'C')
        rows[1307][3] = 11
        with self.assertRaisesRegex(ValueError, 'picker'):
            duplicate_entry(rows, 793, 'B')

    def test_no_random_exception_for_other_runs(self):
        with self.assertRaisesRegex(ValueError, 'Song differs'):
            compare(self.house, self.town, 729, 'B')
