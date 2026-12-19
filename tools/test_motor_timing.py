import unittest

import numpy as np

from compare_motor_timing import elapsed, first_change, gain_steps, RATE


class MotorTimingTests(unittest.TestCase):
    def test_clock_wrap(self):
        a = np.zeros((2, 3), dtype='<u4')
        hands = np.zeros_like(a)
        a[0, 2] = 0xffffffff
        hands[1, 2] = 1
        a[1, 2] = 268123479
        self.assertEqual(elapsed(a, hands, 0, 1), 1)

    def test_first_stereo_change(self):
        x = np.zeros((2*RATE, 2), dtype='<i2')
        y = x.copy()
        y[50, 0] = 2
        x[RATE, 1] = -32768
        y[RATE, 1] = 32767
        self.assertEqual(first_change(x, y, 1), 0)
        with self.assertRaises(ValueError):
            first_change(x, x, 1)
        with self.assertRaises(ValueError):
            first_change(x, y[:-1], 1)

    def test_gain_step_shape(self):
        levels = np.linspace(.3125, 1, 9)
        gain_steps(levels, 1)
        levels[4] = levels[3]
        with self.assertRaises(ValueError):
            gain_steps(levels, 1)
