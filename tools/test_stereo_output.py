import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from check_stereo_output import compare


@unittest.skipIf(np is None, "NumPy required for audio comparisons")
class StereoOutput(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(42)
        self.room = np.zeros((9000, 2))
        self.town = np.zeros_like(self.room)
        for t in (7300, 7600, 7900):
            self.room[t:t+140] = rng.normal(size=(140, 2))
            self.town[t-300:t-160] = self.room[t:t+140]

    def test_distinct_offsets(self):
        self.assertEqual([row[0] for row in compare(self.room, self.town, 100)],
                         [7017, 7317, 7617])

    def test_second_half_mismatch(self):
        self.town[7367:7417, 1] *= -1
        with self.assertRaises(ValueError):
            list(compare(self.room, self.town, 100))

    def test_channel_gain(self):
        self.town[:, 0] *= .90
        with self.assertRaises(ValueError):
            list(compare(self.room, self.town, 100))

    def test_missing_song(self):
        self.room[7900:] = 0
        with self.assertRaises(ValueError):
            list(compare(self.room, self.town, 100))
