import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_instrument_pickup import overlap, waveform, trial, CONTROLS, SPAN


@unittest.skipIf(np is None, 'Instrument playback requires NumPy')
class InstrumentPickup(unittest.TestCase):
    def test_changed_release(self):
        sound = np.random.default_rng(12).integers(-4000, 4000, (12000, 2), dtype=np.int16)
        self.assertGreater(waveform(sound, sound)[0], .999)
        for n in (20, -5):
            changed = sound.copy()
            changed[n, 0] = 30000
            with self.assertRaises(ValueError):
                waveform(sound, changed)
        with self.assertRaises(ValueError):
            waveform(sound, sound[:-1])

    def test_overlapping_same_pitch(self):
        x = np.random.default_rng(4).integers(-6000, 6000, (12000, 2), dtype=np.int16)
        mix = np.pad(x, ((0, 2200), (0, 0)))
        mix[2200:] += x
        self.assertEqual(overlap(mix, x, x, 2), 0)
        with self.assertRaises(ValueError):
            overlap(mix, x, x, 4)
        with self.assertRaises(ValueError):
            overlap(mix[:-5], x, x, 2)
        mix[2200:12000] -= x[2200:]
        with self.assertRaises(ValueError):
            overlap(mix, x, x, 2)

    def test_live_transfer(self):
        item = 0x2bed
        starts = (*CONTROLS, 996)
        rows = [[0]*16 for _ in range(SPAN)]
        for t in range(540, SPAN):
            r = rows[t]
            r[0], r[7], r[9], r[10] = 0x29f0, item, 1, 2
            r[2] = item if 1004 <= t < 1090 else 0x29f0 if t >= 1141 else 0x7ffe
            r[4] = 166 if 1002 <= t < 1032 else 12
            r[8] = int(t-1 in starts)
            r[12] = 2 if t < 1004 else 6 if t < 1011 else 999
            r[13] = 7 if t >= 1004 else int(t-1 not in starts)
            r[15] = 2048 if t in (*range(1000, 1004), *range(1140, 1144)) else int(
                t in starts or t-1 in starts)
        self.assertEqual(len(trial(rows, item, 4, True, None)), 8)
        for t, field in ((997, 8), (1004, 2), (1005, 13), (1008, 12), (1141, 2)):
            rows[t][field] ^= 1
            with self.assertRaises(ValueError):
                trial(rows, item, 4, True, None)
            rows[t][field] ^= 1
