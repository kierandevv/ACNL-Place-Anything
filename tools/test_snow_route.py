import struct
import unittest

from check_snow_route import CASES, STEPS, check_wait, validate


class WinterTrace(unittest.TestCase):
    def setUp(self):
        self.rows = []
        self.samples = []
        for t in range(STEPS):
            r, s = [0] * 64, [0] * 24
            s[0], s[4], s[6] = t, 1600, 912
            r[5], r[7] = struct.unpack('<II', struct.pack('<ff', s[4], s[6]))
            s[12:18] = [0x30000000, 0xc50570, 0xc484b0, 1456, 112, 912]
            if 70 <= t < 310:
                s[11], r[4] = 0xff6a, 1 << 29
            if t >= 180:
                s[17] = 940
            self.rows.append(r)
            self.samples.append(s)

    def check_trace(self):
        return validate(self.rows, list(map(tuple, self.samples)), False, CASES[0])

    def test_control(self):
        self.assertEqual(len(self.check_trace()), STEPS)

    def test_partial_capture(self):
        self.samples = self.samples[:60]
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            self.check_trace()

    def test_transient_errors(self):
        for t, column, value, reason in (
                (90, 4, 1599, 'Player'), (120, 11, 0, 'stick'),
                (200, 12, 0, 'actor'), (78, 15, 1360, 'placement'),
                (250, 17, 912, 'deflection')):
            with self.subTest(reason=reason):
                previous = self.samples[t][column]
                self.samples[t][column] = value
                with self.assertRaisesRegex(ValueError, reason):
                    self.check_trace()
                self.samples[t][column] = previous

    def test_unexpected_restoration(self):
        self.rows[88][9] = 1
        with self.assertRaisesRegex(ValueError, 'empty control'):
            self.check_trace()

    def test_independent_release(self):
        for i, s in enumerate(self.samples):
            if i >= 85:
                s[15:18] = [1456, 112, 1072]
            if i >= 87:
                self.rows[i][8] = self.rows[i][11] = 1
                self.rows[i][16] = 33
            if i >= 116:
                self.rows[i][13] = 1
        samples = list(map(tuple, self.samples))
        self.assertEqual(check_wait(self.rows, samples, 32, 0, 1456, 912), 2)
        self.rows[84][8] = 1
        with self.assertRaisesRegex(ValueError, 'timing'):
            check_wait(self.rows, samples, 32, 0, 1456, 912)
        self.rows[84][8] = 0
        self.rows[88][16] = 0
        with self.assertRaisesRegex(ValueError, 'lost'):
            check_wait(self.rows, samples, 32, 0, 1456, 912)
