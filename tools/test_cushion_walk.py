import unittest

from check_cushion_walk import CENTRE, check_landing, passive, seated


class CushionWalk(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for t in range(1101):
            row = [0]*16
            row[1:3] = CENTRE if t < 1049 else (1040, 944)
            row[8] = 174 << 8 | 124
            row[9] = 41 << 16 if t < 1050 else 0
            row[14:] = (1040, 944) if t < 1010 else (1456, 1072)
            if t in (910, 1020):
                row[0] = 2 << 28
            self.rows.append(row)
        self.rows[945][8] = 127
        self.rows[946][8] = 178 << 8 | 127
        self.rows[1021][8] = 125
        self.rows[1023][8] = 175 << 8 | 126
        self.rows[1100][1] = 862

    def check(self):
        check_landing(list(map(tuple, self.rows)), 'A', 14)

    def test_release(self):
        self.check()

    def test_ownership_required(self):
        self.rows[810][9] = 0
        self.assertFalse(seated(tuple(self.rows[810])))
        with self.assertRaisesRegex(ValueError, 'approach'):
            self.check()

    def test_blocked_motion(self):
        self.rows[972][1] -= 1
        with self.assertRaisesRegex(ValueError, 'Moved'):
            self.check()

    def test_stale_owner(self):
        self.rows[1050][9] = 41 << 16
        with self.assertRaisesRegex(ValueError, 'clean exit'):
            self.check()

    def test_passive_retirement_and_missing_ball(self):
        rows = [[0]*16 for _ in range(4)]
        rows[0][3] = rows[0][5] = rows[0][7] = 1
        for t, row in enumerate(rows):
            row[13] = 0x408 if t < 2 else 0x407
            if t < 2:
                row[11:13] = (1200+t, 912)
        self.assertEqual(passive(list(map(tuple, rows))), 1)
        rows[2][13] += 1
        with self.assertRaisesRegex(ValueError, 'collision'):
            passive(list(map(tuple, rows)))
