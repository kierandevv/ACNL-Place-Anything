import unittest

try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest('PCM checks require NumPy')

from compare_record_release import measure, mixer, ownership


class RecordRelease(unittest.TestCase):
    def test_song_precedes_mechanical_pan(self):
        for mechanical in (False, True):
            rows = [[0]*16 for _ in range(12)]
            for i, row in enumerate(rows):
                row[8] = i
                values = (1., 0.) if i < 4+mechanical else (.01253, -1.)
                row[9:11] = np.asarray(values, dtype='<f4').view('<u4')
            mixer(rows, 4, mechanical)
            with self.assertRaises(ValueError):
                mixer(rows, 4, not mechanical)
            rows[5][8] -= 1
            with self.assertRaises(ValueError):
                mixer(rows, 4, mechanical)

    def test_positions(self):
        clip = np.ones((5700, 2), dtype=np.int16)
        self.assertEqual(measure(clip, False), (0, 0))
        clip[100:, 1] = 0
        clip[-1, 0] = -38
        self.assertEqual(measure(clip, True), (5600, 38))
        with self.assertRaises(ValueError):
            measure(clip, False)
        with self.assertRaises(ValueError):
            measure(clip[:, ::-1], True)
        clip[-1, 0] = -32768
        with self.assertRaises(ValueError):
            measure(clip, True)

    def test_missing_audio(self):
        with self.assertRaises(ValueError):
            measure(np.zeros((6000, 2)), False)

    def test_handoff_rejects_false_pickup_and_lost_source(self):
        rows = [[0]*16 for _ in range(2020)]
        for i, r in enumerate(rows):
            r[2] = 0x7ffe if i < 1761 else 0x2c46
            r[4] = r[6] = 0xffffffff
        for start, end, song, source, cue, tail in (
                (693, 1115, 0, 1, 0x1000867, 7),
                (1139, 1495, 3, 0, 0x1000869, 3),
                (1519, 1768, 0, 1, 0x1000867, 1)):
            for r in rows[start:end]:
                r[4:8] = song, 7, source, start
            for r in rows[end:end+6]:
                r[5] = 8
            for r in rows[start:end+tail]:
                r[15] = cue
        def verify():
            ownership(list(map(tuple, rows)), True)
        verify()
        for frame, field, wrong in ((1761, 2, 0x7ffe), (1190, 6, 1), (1600, 7, 0),
                                    (1900, 5, 7), (1121, 15, 0)):
            with self.subTest(frame=frame):
                value = rows[frame][field]
                rows[frame][field] = wrong
                with self.assertRaises(ValueError):
                    verify()
                rows[frame][field] = value
