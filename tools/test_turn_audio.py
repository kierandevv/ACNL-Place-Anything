import unittest

import numpy as np

from compare_table_turn_audio import levels
from compare_turn_audio import TURN, verify


class TurnAudioTests(unittest.TestCase):
    def test_table_source(self):
        reference = np.tile(np.array([[1000, -800], [-500, 300]]), (7104, 1))[:14207]
        levels(reference, reference, False)
        upper = reference[:-1]*.97
        levels(reference, upper, True)
        with self.assertRaisesRegex(ValueError, 'waveform'):
            levels(reference, reference*.97, False)
        with self.assertRaisesRegex(ValueError, 'level or pan'):
            levels(reference, upper*[1, .99], True)
        with self.assertRaisesRegex(ValueError, 'level or pan'):
            levels(reference, upper[::-1], True)

    def test_motion_and_sound(self):
        rows = [[0]*16 for _ in range(600)]
        for t, row in enumerate(rows):
            row[0] = 0x2b32
            row[5] = int(t < 138 or t >= 521)
            row[13] = 2
            row[15] = int(320 <= t < 465)
            if 347 <= t < 359:
                row[15] |= 0x20000000
            if 412 <= t < 424:
                row[15] |= 0x10000000
        for start, clip in ((348, 165), (413, 164)):
            rows[start][7] = TURN
            for t in range(start, start+15):
                rows[t][13] = 3
            for t in range(start+1, start+25):
                rows[t][3] = clip
        rows[400][12] = 0xc000
        rows[521][13] = 6
        verify(rows, 0x2b32)
        for t, j, value in ((347, 15, 1), (348, 6, TURN), (413, 7, 0), (420, 8, 0x1000965),
                            (400, 12, 0), (349, 3, 164), (413, 13, 2), (521, 5, 0)):
            with self.subTest(t=t, j=j):
                original = rows[t][j]
                rows[t][j] = value
                with self.assertRaises(ValueError):
                    verify(rows, 0x2b32)
                rows[t][j] = original
