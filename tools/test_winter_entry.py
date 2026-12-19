import struct
import unittest

from check_winter_entry import LABS, ORDER, collision_sample, crossing, inspect


class WinterEntry(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for tick in range(2400):
            r = [0]*64
            r[0:4] = 2, tick, 0, 0xffffffff
            if tick >= 1500:
                r[3] = tick-1500
                r[5], r[7] = struct.unpack('<II', struct.pack('<ff', 1600, 912))
                r[6] = r[9] = r[10] = 0xffffffff
                r[53] = 39
            self.rows.append(tuple(r))

    def test_crossover(self):
        for lab in LABS:
            self.assertEqual({order.index(lab)//2 for order in ORDER}, set(range(4)))
        self.assertEqual(inspect(self.rows, 2), (0, 0, 39, 0, 0))

    def test_short_or_mislabeled(self):
        for rows, mode in ((self.rows[:-1], 2), (self.rows, 3)):
            with self.assertRaisesRegex(ValueError, 'mislabelled'):
                inspect(rows, mode)

    def test_transient_and_settled_errors(self):
        for tick, column, value, message in (
                (500, 49, 101, 'capacity'), (1800, 53, 38, 'Collision'),
                (1900, 9, 1, 'actor'), (2000, 60, 1 << 31, 'disturbed')):
            with self.subTest(tick=tick):
                rows = self.rows.copy()
                r = list(rows[tick])
                r[column] = value
                rows[tick] = tuple(r)
                with self.assertRaisesRegex(ValueError, message):
                    inspect(rows, 2)

    def test_first_matrix_and_retirement(self):
        r = [0]*64
        r[8] = r[9] = 1
        r[53] = 7
        self.assertEqual(collision_sample(r, 0), 1 << 32)
        r[11] = 1
        with self.assertRaisesRegex(ValueError, 'Collision'):
            collision_sample(r, 1 << 32)
        r[53] = 8
        self.assertEqual(collision_sample(r, 1 << 32), 1 << 32)
        r[8] = r[9] = r[11] = 0
        self.assertEqual(collision_sample(r, 1 << 32), 0)
        with self.assertRaisesRegex(ValueError, 'Collision'):
            collision_sample(r, 0)

    def test_walk_cannot_pass_with_unseen_actor(self):
        rows = []
        for tick in range(6000):
            r = [0]*64
            r[1] = tick
            r[3] = tick if tick < 4200 else 0xffffffff
            x = 1600 if tick == 0 or tick//420 % 2 else 860
            r[5], r[7] = struct.unpack('<II', struct.pack('<ff', x, 912))
            r[53] = 8 if tick == 2 else 7
            if tick == 1:
                r[6] = r[9] = 1
            rows.append(tuple(r))
        with self.assertRaisesRegex(ValueError, 'Retired before'):
            crossing(rows, 0)
