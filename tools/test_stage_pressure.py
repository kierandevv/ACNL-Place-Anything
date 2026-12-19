import unittest

from check_stage_pressure import check_blocked, MINIMUM


class StagePressure(unittest.TestCase):
    def setUp(self):
        self.rows = [[0]*16 for _ in range(6)]
        for row in self.rows:
            row[3] = 1
            row[12] = MINIMUM
        for row in self.rows[1:3]:
            row[12] -= 1
            row[13] = 1 << 15
            row[10] = (1 << 30) | 51
        self.rows[4][10] = (1 << 30) | (37 << 8)
        self.rows[5][6] = 1 << 5

    def test_recovery(self):
        self.assertEqual(check_blocked(self.rows, 1, 3, True), 1)
        self.rows[2][3] = 0
        self.assertEqual(check_blocked(self.rows, 1, 3, False), 1)
        with self.assertRaisesRegex(ValueError, 'retained'):
            check_blocked(self.rows, 1, 3, True)

    def test_no_pressure_eviction_or_admission(self):
        for event in ((3 << 30) | 51, 1 << 30, (1 << 30) | 53):
            self.rows[1][10] = event
            with self.assertRaisesRegex(ValueError, 'Replacement'):
                check_blocked(self.rows, 1, 3, True)

    def test_reject_incomplete_recovery(self):
        self.rows[5][6] = 0
        with self.assertRaisesRegex(ValueError, 'matrix'):
            check_blocked(self.rows, 1, 3, True)
        self.rows[3][12] = 0
        with self.assertRaisesRegex(ValueError, 'release'):
            check_blocked(self.rows, 1, 3, True)
