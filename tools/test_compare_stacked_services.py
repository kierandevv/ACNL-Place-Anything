import unittest

from compare_stacked_services import note, rapid_stack, result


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

    def test_rapid_table_notes(self):
        base, top = 0x29f0, 0x2bed
        for t in range(540, 971):
            row = self.rows[t]
            row[0], row[7], row[9], row[10], row[12] = base, top, 1, 2, 2
            block, tick = divmod(t-540, 60)
            if block < 6 and tick < 40:
                row[15] = int(tick % (block+2) < (1 if block < 2 else 2))
            if 910 <= t < 945 and t % 24 < 4:
                row[15] = 2
            prev = self.rows[t-1]
            if prev[15] == 1 and not self.rows[t-2][15]:
                row[8], row[13] = t, 0
            else:
                row[8], row[13] = prev[8], prev[13]+1
        self.rows[542][4] = 159
        self.rows[1004][2] = top
        self.rows[1141][2] = base
        self.rows = list(map(tuple, self.rows))
        rapid_stack(self.rows, self.rows, base, top, True)
        for t, field, value in ((543, 8, 541), (544, 13, 0), (620, 9, 0),
                                (660, 15, 0), (700, 14, 1), (705, 6, 61)):
            town = self.rows.copy()
            town[t] = town[t][:field]+(value,)+town[t][field+1:]
            with self.assertRaises(ValueError):
                rapid_stack(self.rows, town, base, top, True)
