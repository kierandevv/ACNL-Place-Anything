import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_instrument_audio import SPAN, TAPS, check_pending, check_returns, compare, whiten, match, rapid_pair


@unittest.skipIf(np is None, 'Instrument recordings require NumPy')
class InstrumentAudio(unittest.TestCase):
    def test_rapid_reach_and_voice(self):
        item = 0x2ed6
        rows = [[item, i, 0x7ffe, 1, 0, 0, 1, int(i in (300, 304)), 0, 0,
                 0 if i in (301, 305) else 1, 23, 12, 2, 6, 0] for i in range(SPAN)]
        for t in range(305, SPAN):
            rows[t][6] = 2
        rows[300][6] = 0
        for t in range(960, SPAN):
            rows[t][2] = item if t > 960 else 0x7ffe
            rows[t][7] = 2048 if t < 965 else 0
            rows[t][12] = 37 if 962 <= t < 988 else 12
        starts = {300: 1, 304: 1}
        with self.assertRaises(ValueError):
            rapid_pair(rows, rows, item, {300: 2, 304: 1})
        self.assertEqual(rapid_pair(rows, rows, item, starts), 2)
        for tick, field, value in ((304, 7, 0), (305, 6, 0), (305, 6, 1), (305, 11, 42), (306, 12, 159),
                                   (307, 10, 0), (307, 3, 0), (961, 2, 0x7ffe), (987, 12, 12)):
            bad = rows.copy()
            bad[tick] = rows[tick].copy()
            bad[tick][field] = value
            with self.assertRaises(ValueError):
                rapid_pair(rows, bad, item, starts)

    def test_pending_worker_must_cancel_before_heap_clear(self):
        rows = [(i, mask, mask, i, 0xffff, 16, 103732, 1009116, 1,
                 i, i, 0, i, i+7*(i == 3), 0, door)
                for i, mask, door in ((0, 0, 0), (1, 0, 512), (2, 0, 1536), (3, 127, 3584))]
        check_pending(rows, 16, overlap=True)
        for field in (1, 2, 3, 9, 10, 11, 12, 13, 14, 15):
            bad = list(rows[-1])
            bad[field] ^= 1
            with self.assertRaises(ValueError):
                check_pending(rows[:-1]+[tuple(bad)], 16, overlap=True)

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
