"""Synthetic signals only. No private sound or game data."""
import unittest

try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest('PCM checks require NumPy')

from compare_motor import MOTOR, check_step, isolated_error, locate, measure, time_handles, windows


class MotorTests(unittest.TestCase):
    def test_listener_follows_step(self):
        house = np.array([[399, 368, 28.46, 1, 1, 1, 0],
                          [399, 336, 28.46, 1, 1, 1, 0],
                          [367, 336, 28.46, 1, 1, 1, 0]])
        town = house.copy()
        town[:, :2] += 608
        check_step(house, town, False)
        town[1, 2] = 46.81
        with self.assertRaises(ValueError):
            check_step(house, town, False)
        with self.assertRaises(ValueError):
            check_step(house[:2], house[:2]+[608,608,0,0,0,0,0], False)

    def test_isolated_decay(self):
        ref = np.ones((61365, 2), dtype=np.int16)
        ref[:39000] = 12000
        self.assertEqual(isolated_error(ref, ref), 0)
        quiet = ref.copy()
        quiet[-1000:, 1] = 0
        for bad in (ref[:-1], quiet, -ref):
            with self.assertRaises(ValueError):
                isolated_error(ref, bad)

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

    def test_elapsed_across_low_word_wrap(self):
        rows = [[0]*16 for _ in range(5)]
        for i, row in enumerate(rows):
            ticks = (1 << 32) - 1 + i*67030870
            row[5], row[8] = divmod(ticks, 1 << 32)
            row[6] = MOTOR if i < 4 else 0
        np.testing.assert_allclose(time_handles(rows, [0]), [[4, 1, .25]])
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            time_handles(rows[:-1], [0])
        rows[2] = rows[1]
        with self.assertRaisesRegex(ValueError, 'Nonmonotonic'):
            time_handles(rows, [0])
