import unittest

from check_walk_turns import handoff


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.before = [0]*64
        self.after = [0]*64
        self.before[9] = self.after[9] = 0xffffffff
        self.before[16], self.after[16] = 41, 21
        self.after[62] = 1 << 29 | 41 << 16 | 20 << 8 | 8
        self.pieces = {40: (0x2d42, 33, 29, 0, 0, 0), 20: (0x2d42, 45, 27, 0, 0, 0)}

    def check(self, run=2505):
        return handoff(self.before, self.after, self.pieces, run)

    def test_same_actor_and_model(self):
        self.assertTrue(self.check())
        self.before[16] = 40
        with self.assertRaises(ValueError):
            self.check()
        self.before[16] = 41
        self.pieces[20] = (0x2d42, 45, 27, 1, 0, 0)
        with self.assertRaises(ValueError):
            self.check()

    def test_pressure_threshold(self):
        self.after[62] += 53-8
        self.before[9] = self.after[9] = 0xffffff
        with self.assertRaises(ValueError):
            self.check()
        self.assertTrue(self.check(2506))
        with self.assertRaises(ValueError):
            self.check(2507)
        self.before[9] = self.after[9] = 0xfffffff
        self.assertTrue(self.check(2507))
        self.before[9] = self.after[9] = 0x7fffff
        with self.assertRaises(ValueError):
            self.check(2506)

    def test_position_mismatch_even_without_handoff(self):
        self.after[62] = 0
        self.assertFalse(self.check())
        for bit in (28, 29):
            self.after[60] = 1 << bit
            with self.assertRaises(ValueError):
                self.check()
