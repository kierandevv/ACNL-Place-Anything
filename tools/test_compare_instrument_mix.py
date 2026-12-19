import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_instrument_mix import probe, SIZE


@unittest.skipIf(np is None, 'Instrument playback requires NumPy')
class InstrumentMix(unittest.TestCase):
    def test_recover_both_channels(self):
        rng = np.random.default_rng(19)
        ref = rng.integers(-4000, 4000, size=(SIZE, 2))
        mix = rng.normal(0, 1200, (50000, 2))
        with self.assertRaises(ValueError):
            probe(ref, mix, 30000)
        mix[29000:29000+SIZE] += ref*[.7, 1.1]
        index, _, _, levels, peaks = probe(ref, mix, 30000)
        self.assertEqual(index, 29000)
        self.assertEqual(peaks, 0)
        np.testing.assert_allclose(levels, [.7, 1.1], atol=.03)
        mix[15000:15000+SIZE] = ref
        with self.assertRaises(ValueError):
            probe(ref, mix, 30000)
