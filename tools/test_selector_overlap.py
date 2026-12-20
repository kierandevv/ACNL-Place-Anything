import unittest

try:
    import numpy as np
except ImportError:
    np = None

from check_selector_overlap import separate


@unittest.skipIf(np is None, 'NumPy needed to compare audio')
class Overlap(unittest.TestCase):
    def setUp(self):
        self.click = np.array([[3, 1], [-1, 2], [1, 2]], dtype=np.int16)
        self.mix = np.array([[3, 1], [-1, 2], [4, 3], [-1, 2], [1, 2]], dtype=np.int16)

    def test_sum(self):
        self.assertEqual(separate(self.mix, [self.click]*2), [0, 2])

    def test_truncated(self):
        with self.assertRaises(ValueError):
            separate(self.mix[:-1], [self.click]*2)

    def test_only_right_changed(self):
        self.mix[-1, 1] += 1
        with self.assertRaises(ValueError):
            separate(self.mix, [self.click]*2)

    def test_unexpected_repeat(self):
        with self.assertRaises(ValueError):
            separate(self.mix, [self.click])

    def test_missing_repeat(self):
        with self.assertRaises(ValueError):
            separate(self.mix, [self.click]*3)
