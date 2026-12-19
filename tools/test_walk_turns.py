import unittest

from check_walk_turns import handoff, removal_stats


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

class HeapRemovalTests(unittest.TestCase):
    def setUp(self):
        self.play = [[0]*64 for _ in range(3)]
        prev, now, following = self.play
        prev[6] = 3
        now[6] = 1
        now[62] = (1 << 31) | (2 << 16) | 53
        now[14] = now[15] = 140000
        now[4] = (1 << 29) | 90000
        now[61] = now[63] = 90000
        following[61] = 99000

    def test_recovery_requires_contiguous_space(self):
        self.assertEqual(removal_stats(self.play, 1, 2), [1, 1, 1, 1, 0, 0, 0])
        following = self.play[-1]
        following[62] = 1 << 31
        following[14] = 155000
        following[61] = following[63] = 90000
        self.assertEqual(removal_stats(self.play, 1, 2), [1, 1, 0, 0, 1, 1, 0])

    def test_reject_unexpected_heap_or_actor_change(self):
        for index in (6, 14, 61, 63):
            self.play[1][index] ^= 1
            with self.assertRaises(ValueError):
                removal_stats(self.play, 1, 2)
            self.play[1][index] ^= 1
