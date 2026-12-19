import unittest

from compare_pickup_fade import compare


class PickupFadeTests(unittest.TestCase):
    def test_audio_buffer_variation(self):
        compare(-110, -171)

    def test_extra_update(self):
        with self.assertRaises(ValueError):
            compare(-143, 953)

    def test_premature_stop(self):
        with self.assertRaises(ValueError):
            compare(-143, -1240)
