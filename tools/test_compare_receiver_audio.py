import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_receiver_audio import hands, hour_change, match, strikes


@unittest.skipIf(np is None, 'Receiver audio checks require NumPy')
class ReceiverTests(unittest.TestCase):
    def test_stereo_match(self):
        ref = np.random.default_rng(7).normal(size=(1000, 2))
        audio = np.pad(ref, ((32728, 1000), (0, 0)))
        score, time = match(ref, audio, 1., .02, 2)
        self.assertAlmostEqual(score, 1.)
        self.assertAlmostEqual(time, 1.)
        with self.assertRaises(ValueError):
            match(ref, audio[:500], 1., .02, 2)

    def test_natural_chime(self):
        rows = [[0]*16 for _ in range(6640)]
        for i, r in enumerate(rows):
            r[3], r[12], r[14] = (12, 59, 59) if i < 1500 else (13, 0, 0)
        rows[1500][8], rows[1501][11], rows[6481][2] = 1, 0x1000863, 0x29fe
        rows = list(map(tuple, rows))
        hour_change(rows, 0x29fe, 0x1000863)
        rows[1600] = rows[1501]
        with self.assertRaises(ValueError):
            hour_change(rows, 0x29fe, 0x1000863)

    def test_strike_spacing(self):
        rows = [[0]*16 for _ in range(1800)]
        for r in rows:
            r[0], r[2], r[13] = 0x29fe, 0x7ffe, 2
        rows[680][3], rows[681][3], rows[681][8] = 11, 12, 12
        rows[1250][8], rows[1641][2] = 255, 0x29fe
        for i in range(12):
            rows[682+45*i][6] = 0x1000863
        strikes(rows, 0x29fe, 0x1000863, 45)
        rows[727][6] = 0
        with self.assertRaises(ValueError):
            strikes(rows, 0x29fe, 0x1000863, 45)

    def test_tilted_clock(self):
        rows = np.zeros((920, 16), dtype=np.uint32)
        matrices = rows.view(np.float32)
        for t in range(600, 800):
            rows[t, :8] = 0x2a97, t, 0x7ffe, 3, 15, 0, 1, 1+t%2
            theta = np.radians((97.5, 90, 0, 0)[t%4])
            matrices[t, 8:10] = np.cos(theta), np.sin(theta)
            matrices[t, 12] = -.57*np.sin(theta)
        rows[801, 2] = 0x2a97
        hands(rows, 0x2a97, 800)
        matrices[605, 8:10] = 1, 0
        with self.assertRaises(ValueError):
            hands(rows, 0x2a97, 800)
