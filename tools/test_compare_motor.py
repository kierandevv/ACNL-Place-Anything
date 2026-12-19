"""Synthetic signals only. No private sound or game data."""
import unittest

import numpy as np

from compare_motor import locate, measure, windows


class MotorTests(unittest.TestCase):
    def test_boundary_and_multiple_events(self):
        rng = np.random.default_rng(72)
        signal = rng.normal(0, 500, (640, 2))
        out = np.zeros((530000, 2))
        # Across FFT block boundaries, including the exact last valid start.
        positions = [0, 262144-640, 524288-1280, len(out)-len(signal)]
        for i in positions:
            out[i:i+len(signal)] = signal
        self.assertEqual(locate(signal, out, 2400), positions)

    def test_empty(self):
        data = np.zeros((300, 2))
        with self.assertRaises(ValueError):
            locate(data, data)
        self.assertEqual(locate(np.arange(600).reshape(300, 2)**2, data[:100]), [])
        with self.assertRaises(ValueError):
            windows(data, [30])

    def test_missing_channel_and_clipped_release(self):
        rng = np.random.default_rng(312)
        ref = rng.normal(size=(3000, 2))
        gain, score = measure(ref, ref*.94)
        np.testing.assert_allclose(gain, .94)
        self.assertAlmostEqual(score, 1)
        for bad in (ref*[1, 0], ref*[1, .5], ref*2, ref[:100], np.roll(ref, 10, axis=0),
                    ref + 1.2*np.roll(ref, 10, axis=0)):
            with self.assertRaises(ValueError):
                measure(ref, bad)
        cut = ref.copy()
        cut[1200:] = 0
        with self.assertRaises(ValueError):
            measure(ref, cut)
