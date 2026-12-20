import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from check_flame_video import midpoints


@unittest.skipIf(np is None, 'Video comparisons require NumPy')
class FlameTests(unittest.TestCase):
    @staticmethod
    def signal():
        values = np.zeros((200, 6, 6, 3))
        values[38:157] = [215, 144, 75]
        return values

    def test_floor_and_wall(self):
        values = self.signal()
        self.assertEqual(midpoints(values, 35, False), (3, 2))
        self.assertEqual(midpoints(np.roll(values, 5, axis=0), 40, True), (3, 2))

    def test_no_visible_flame(self):
        with self.assertRaisesRegex(ValueError, 'contrast'):
            midpoints(np.zeros_like(self.signal()), 35, False)
        with self.assertRaisesRegex(ValueError, 'warm'):
            midpoints(self.signal()[:, :, :, ::-1], 35, False)

    def test_persistent_or_interrupted(self):
        for t in (88, 190):
            values = self.signal()
            values[t] = values[0 if t == 88 else 100]
            with self.assertRaisesRegex(ValueError, 'unstable'):
                midpoints(values, 35, False)

    def test_early_or_late(self):
        for shift in (-1, 1):
            with self.assertRaisesRegex(ValueError, 'midpoint'):
                midpoints(np.roll(self.signal(), shift, axis=0), 35, False)
