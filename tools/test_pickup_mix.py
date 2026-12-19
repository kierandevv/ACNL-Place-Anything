import unittest

import numpy as np

from compare_pickup_mix import detect, validate, RATE


class PickupMixTests(unittest.TestCase):
    def test_both_signals_needed(self):
        rng = np.random.default_rng(91)
        mix = rng.integers(-200, 200, (6*RATE, 2), dtype=np.int16)
        ref = rng.integers(-900, 900, (RATE//4, 2), dtype=np.int16)
        absent = detect(ref, mix, 4, .1)
        mix[4*RATE:4*RATE+len(ref)] += ref
        found = detect(ref, mix, 4, .1)
        validate((found, found, .01))
        for bad in ((absent, found, 0), (found, absent, 0), (found, found, .033)):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_reject_similar_control(self):
        sound = (4, .8, .7, 1)
        with self.assertRaises(ValueError):
            validate((sound, sound, 0))
