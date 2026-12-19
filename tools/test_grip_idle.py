import unittest

from compare_grip_idle import first_idle, movement


class GripIdle(unittest.TestCase):
    def test_anchor_requires_uninterrupted_close(self):
        rows = [(0, 0, 0, 2, 26)]*23 + [(0, 0, 0, 0, 12)]
        self.assertEqual(first_idle(rows, 0), 23)
        rows[19] = (0, 0, 0, 0, 28)
        with self.assertRaises(ValueError):
            first_idle(rows, 0)

    def test_early_release(self):
        for start, clip in ((0, 163), (160, 161), (320, 163)):
            for duration in (36, 46):
                self.assertEqual(movement(start+duration, duration)[:2], (0, clip))
                self.assertEqual(movement(start+59, duration)[:2], (0, clip))
                self.assertEqual(movement(start+60, duration)[:2], (0, 159))
                self.assertEqual(movement(start+61, duration)[:2], (0, 12))
            self.assertEqual(movement(start+61, 80)[:2], (1, 159))
