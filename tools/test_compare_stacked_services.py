import unittest

from compare_stacked_services import note, result


class StackedTest(unittest.TestCase):
    def setUp(self):
        self.rows = [[0]*16 for _ in range(1240)]
        for t, row in enumerate(self.rows):
            row[13] = t
            row[3] = 6

    def test_note_on_first_update(self):
        self.rows[541][8] = 1
        self.rows[541][13] = 0
        note(self.rows, True)
        with self.assertRaises(ValueError):
            note(self.rows, False)

    def test_quiet_reach(self):
        note(self.rows, False)
        self.rows[560][8] = 1
        with self.assertRaises(ValueError):
            note(self.rows, False)

    def test_voice_clock_not_reset(self):
        self.rows[541][8] = 1
        with self.assertRaises(ValueError):
            note(self.rows, True)

    def test_bank_behind_minifridge(self):
        result(self.rows, self.rows, 0x2f56, 0x2ca3, False)
        self.rows[640][8] = 1
        with self.assertRaises(ValueError):
            result(self.rows, self.rows, 0x2f56, 0x2ca3, False)

    def test_bank_over_table(self):
        for row in self.rows[:546]:
            row[8] = 1
        result(self.rows, self.rows, 0x29f0, 0x2ca3, True)
        self.rows[546][8] = 1
        with self.assertRaises(ValueError):
            result(self.rows, self.rows, 0x29f0, 0x2ca3, True)
