import unittest

import numpy as np

from compare_record_release import measure


class RecordRelease(unittest.TestCase):
    def test_positions(self):
        clip = np.ones((5700, 2), dtype=np.int16)
        self.assertEqual(measure(clip, False), (0, 0))
        clip[100:, 1] = 0
        clip[-1, 0] = -38
        self.assertEqual(measure(clip, True), (5600, 38))
        with self.assertRaises(ValueError):
            measure(clip, False)
        with self.assertRaises(ValueError):
            measure(clip[:, ::-1], True)
        clip[-1, 0] = -32768
        with self.assertRaises(ValueError):
            measure(clip, True)

    def test_missing_audio(self):
        with self.assertRaises(ValueError):
            measure(np.zeros((6000, 2)), False)
