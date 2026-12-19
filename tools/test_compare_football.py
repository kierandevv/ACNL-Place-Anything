import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_football import detect, validate


@unittest.skipIf(np is None, 'Football audio checks require NumPy')
class Football(unittest.TestCase):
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
        scores[:, 2:4] = .5
        scores[::2, 4] = scores[1::2, 5] = .4
        validate(scores)
        for column in (0, 1, 2, 4, 6, 7):
            bad = scores.copy()
            bad[0, column] = 0 if column in (2, 4) else .11
            with self.assertRaises(ValueError):
                validate(bad)
        scores[3, 5] = np.nan
        with self.assertRaises(ValueError):
            validate(scores)
