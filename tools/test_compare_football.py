import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_football import detect, templates, validate


@unittest.skipIf(np is None, 'Football audio checks require NumPy')
class Football(unittest.TestCase):
    @patch('compare_football.verify_archive')
    @patch('compare_football.wave')
    def test_bends_match_a_fractional_pitch(self, wave, verify):
        rng = np.random.default_rng(23)
        signal = rng.normal(size=12532)
        wave.return_value = signal, 16000
        bends = list(templates(b'test', bends=True))
        self.assertEqual(len(bends), 70)
        verify.assert_called_once_with(b'test')
        # Ten 1/64-semitone steps above the recorded pitch.
        positions = np.arange(0, len(signal)-1, 16000/32728 * 2**(10/768))
        expected = np.diff(np.interp(positions, np.arange(len(signal)), signal))
        np.testing.assert_allclose(bends[39], expected)

    def test_signal_and_control(self):
        rng = np.random.default_rng(10)
        ref = rng.normal(size=16000)
        mix = rng.normal(size=(65000, 2))
        self.assertLess(detect(mix, [np.diff(ref)]), .1)
        mix[240:240+len(ref)] += ref[:, None]
        self.assertGreater(detect(mix, [np.diff(ref)]), .1)
        with self.assertRaises(ValueError):
            detect(np.zeros_like(mix), [np.diff(ref)])

    def test_require_current_evidence_per_model(self):
        scores = np.zeros((20, 8))
        scores[:, 2:6] = .5
        validate(scores)
        for column in range(8):
            bad = scores.copy()
            bad[0, column] = 0 if 2 <= column < 6 else .11
            with self.assertRaises(ValueError):
                validate(bad)
        scores[3, 5] = np.nan
        with self.assertRaises(ValueError):
            validate(scores)
