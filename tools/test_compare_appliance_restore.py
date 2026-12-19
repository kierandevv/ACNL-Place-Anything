import unittest

from compare_appliance_restore import check_rest


class ApplianceRestore(unittest.TestCase):
    def setUp(self):
        self.rows = [[0]*16 for _ in range(180)]
        for row in self.rows:
            row[5], row[12] = 1, 2

    def test_silent_pose(self):
        check_rest(self.rows, 0x2b45, 1, 5, 8)
        self.rows[0][8] = 0x100083d
        with self.assertRaises(ValueError):
            check_rest(self.rows, 0x2b45, 1, 5, 8)

    def test_late_transition(self):
        self.rows[10][5] = 0
        with self.assertRaises(ValueError):
            check_rest(self.rows, 0x2b45, 1, 5, 8)

    def test_washer_motor(self):
        for row in self.rows:
            row[5] = 3
        with self.assertRaises(ValueError):
            check_rest(self.rows, 0x2c40, 3, 5, 8)
        for row in self.rows:
            row[9] = 0x1000841
        check_rest(self.rows, 0x2c40, 3, 5, 8)
        self.rows[45][8] = 0x100083f
        with self.assertRaises(ValueError):
            check_rest(self.rows, 0x2c40, 3, 5, 8)
