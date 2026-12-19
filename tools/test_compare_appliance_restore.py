import unittest

from compare_appliance_restore import COLD, ORDER, check_rest, initial_pose, placement


class ApplianceRestore(unittest.TestCase):
    def setUp(self):
        self.rows = [[0]*16 for _ in range(180)]
        for row in self.rows:
            row[5], row[12] = 1, 2

    def test_cold_catalogue(self):
        self.assertEqual({item for group in COLD.values() for item in group}, set(ORDER))
        self.assertEqual(len(set(ORDER)), 9)
        self.assertEqual({item for item in ORDER if initial_pose(item) == 1},
                         {0x2c40, 0x2c41, 0x2f9c})
        self.assertEqual(placement(0x2e58, 1), bytes.fromhex('582e0000281d040c9f70'))
        self.assertEqual(placement(0x2b45, 2), bytes.fromhex('452b0000281e080c9f70'))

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
