"""Failure checks for the paired tabletop target reader."""
import unittest

from compare_supports import INTERVAL, LAMP, check_tap


class TargetTest(unittest.TestCase):
    def setUp(self):
        self.item = 0x29eb
        self.room = [[0]*16 for _ in range(INTERVAL)]
        for t, row in enumerate(self.room):
            row[0] = self.item
            row[2] = LAMP if 1004 <= t < 1090 else self.item if t >= 1141 else 0x7ffe
            row[3] = 150 if 560 <= t < 710 else 6
            row[4] = 159 if 542 <= t < 549 else 12
            row[5] = 1
            row[9] = int(t < 1011)
            row[10] = int(t < 1148)*2
            row[14] = 3 if 557 <= t < 713 else 1
            row[15] = int(540 <= t < 545)
        self.town = [r[:] for r in self.room]
        self.town[600][3] = 15

    def check(self):
        check_tap(list(map(tuple, self.room)), list(map(tuple, self.town)),
                  self.item, True, False, False)

    def test_action_ids_may_differ(self):
        self.check()

    def test_transient_wrong_target(self):
        self.town[546][5] = 0
        with self.assertRaises(ValueError):
            self.check()

    def test_early_drawer(self):
        self.town[556][14] = 3
        with self.assertRaises(ValueError):
            self.check()

    def test_both_miss_pickup(self):
        for trial in (self.room, self.town):
            trial[1004][2] = 0x7ffe
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_input(self):
        for trial in (self.room, self.town):
            trial[542][15] = 0
        with self.assertRaises(ValueError):
            self.check()
