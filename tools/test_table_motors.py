import unittest

import numpy as np

from compare_table_motors import cue, pickup, MIXER


class MotorTests(unittest.TestCase):
    def test_ticker_and_wrong_source(self):
        pos = np.zeros((90, 24), dtype=np.uint32)
        for t in range(10, 90, 15):
            pos[t:t+4, 16] = 5
        cue(pos, 5, 10, 90, interval=15)
        with self.assertRaises(ValueError):
            cue(pos, 5, 10, 90, interval=15, base=True)
        pos[35, 15] = 5
        with self.assertRaises(ValueError):
            cue(pos, 5, 10, 90, interval=15)

    def test_parent_stays_until_second_pickup(self):
        a = np.zeros((60, 16), dtype=np.uint32)
        hands = np.zeros_like(a)
        pos = np.zeros((60, 24), dtype=np.uint32)
        a[:47, 7] = 1
        a[:17, 9] = 2
        for t, field, slot, item, phase, clip in ((10, 15, 8, MIXER, 13, 166),
                                                  (40, 3, 9, 0x2c44, 6, 37)):
            a[t:t+7, phase] = 6
            a[t+2, 4] = clip
            hands[t-1, slot], hands[t, slot] = 0x7ffe, item
            pos[t:t+7, field] = 0x1000951
        pickup(a, hands, pos, MIXER, 0x2c44, 10, 40, 9)
        for array, row, col in ((hands, 10, 8), (a, 20, 7), (pos, 46, 3)):
            value = array[row, col]
            array[row, col] = 0
            with self.assertRaises(ValueError):
                pickup(a, hands, pos, MIXER, 0x2c44, 10, 40, 9)
            array[row, col] = value
