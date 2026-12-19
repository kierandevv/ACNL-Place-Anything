import unittest

from check_pickup_interruptions import inventory


class PickupMasks(unittest.TestCase):
    def test_exact_partition(self):
        row = [0]*32
        row[8] = 0x1000effd
        row[31] = 2
        self.assertEqual(inventory(row), (0xeffd, 4096, 0, 2))
        # One missing and one duplicate slot can still total sixteen bits.
        row[31] = 1
        with self.assertRaises(ValueError):
            inventory(row)
        row[31] = 0
        with self.assertRaises(ValueError):
            inventory(row)
        row[30] = row[31] = 2
        with self.assertRaises(ValueError):
            inventory(row)
