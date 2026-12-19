import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_instrument_audio import SPAN, TAPS, check_returns, compare, whiten, match


@unittest.skipIf(np is None, 'Instrument recordings require NumPy')
class InstrumentAudio(unittest.TestCase):
    def test_release_and_heap_recovery(self):
        rows = [(i, 127, 127, 7*i, 0xffffffff, 32, 302240, 493020)+(1,)*8
                for i in range(7)]
        check_returns(rows, 32, 6)
        for field, value in ((1, 63), (2, 64), (3, 41), (4, 0xffff), (5, 31),
                             (6, 302208), (7, 493000), (8, 0), (15, 0)):
            bad = rows[-1][:field]+(value,)+rows[-1][field+1:]
            with self.assertRaises(ValueError):
                check_returns(rows[:-1]+[bad], 32, 6)

    def test_no_common_pitch(self):
        rows = [[0]*16 for _ in range(SPAN)]
        other = [r.copy() for r in rows]
        for t in TAPS:
            other[t+1][8] = 0xffff
        audio = np.zeros((800000, 2))
        with self.assertRaisesRegex(ValueError, 'No shared pitch'):
            compare(rows, other, audio, audio, 1, 0)

    def test_template_and_background(self):
        rng = np.random.default_rng(45)
        background = rng.normal(size=(7600, 2))
        source = rng.normal(size=(7600, 2))
        window = rng.normal(size=(16000, 2))
        window[500:8100] += 3*source
        template = whiten(window)
        self.assertGreater(match(whiten(source), template), .5)
        self.assertLess(match(whiten(background), template), .1)
        self.assertTrue(np.isfinite(whiten(np.zeros_like(source))).all())
