import struct
import unittest

from check_switch_levels import check_level, waveforms

try:
    import numpy as np
except ImportError:
    np = None


def bits(value):
    return struct.unpack('<I', struct.pack('<f', value))[0]


class SwitchLevels(unittest.TestCase):
    def test_live_voice(self):
        row = [0]*64
        row[12:15] = [bits(1)]*3
        row[23] = 1
        row[25] = row[52] = 0x1000874
        row[39] = bits(.93493253)
        row[55] = row[60] = bits(1)
        row[58] = bits(34/127)
        check_level(tuple(row), 0x2e61, 0x874)
        for field in (12, 13, 14, 23, 24, 25, 39, 52, 55, 56, 57, 58, 59, 60):
            with self.subTest(field=field):
                changed = row.copy()
                changed[field] = 0 if row[field] else bits(.25)
                with self.assertRaises(ValueError):
                    check_level(tuple(changed), 0x2e61, 0x874)

    @unittest.skipIf(np is None, 'PCM checks require NumPy')
    def test_detects_changed_right_channel_and_incomplete_capture(self):
        from compare_pcm import RATE

        audio = np.zeros((38*RATE, 2), dtype='<i2')
        for t in (16, 26, 36):
            audio[t*RATE:t*RATE+10] = (100, 200)
        self.assertEqual(set(waveforms(audio, 3)), {(0, 10), (1, 10)})
        with self.assertRaises(ValueError):
            waveforms(audio[:36*RATE+20], 3)
        audio[36*RATE+4, 1] += 1
        with self.assertRaises(ValueError):
            waveforms(audio, 3)
