import unittest

import numpy as np

from compare_slide_audio import compare_wave, seconds


class SlideAudioTests(unittest.TestCase):
    def test_tick_wrap(self):
        before, after = [0]*16, [0]*16
        before[14] = 0xffffffff
        after[2] = 1
        self.assertAlmostEqual((seconds(after)-seconds(before))*268123480, 1, places=5)

    def test_both_channels(self):
        ref = np.full((1024, 2), 1000, dtype=np.int16)
        self.assertEqual(compare_wave(ref, ref, 1024), (0, 0))
        for bad in (ref[:-1], ref*0, ref+3, ref[:, :1]):
            with self.assertRaises(ValueError):
                compare_wave(ref, bad, 1024)
        bad = ref.copy()
        bad[0, 1] += 51
        with self.assertRaisesRegex(ValueError, 'waveform'):
            compare_wave(ref, bad, 1024)
        with self.assertRaisesRegex(ValueError, 'Quiet'):
            compare_wave(ref*0, ref*0, 1024)
