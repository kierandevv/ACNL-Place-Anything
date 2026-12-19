import math
import struct
import unittest

from compare_four_cell import turn_sample
from compare_two_cell import check_path


def point(x, y, z):
    return (0,)*11 + struct.unpack('<3I', struct.pack('<3f', x, y, z)) + (0, 0)


def path(centre, side):
    x, y, z = centre
    rows = []
    for t in range(710):
        angle = turn_sample(t, side)[3]*math.tau/65536
        rows.append(point(x+16*math.sin(angle), y+24, z+16*math.cos(angle)))
    return rows


class TwoCellTests(unittest.TestCase):
    def test_west_turn(self):
        self.assertEqual(turn_sample(565, -1), (0x20000001, 159, False, 0))
        self.assertEqual(turn_sample(574, -1), (1, 165, True, 57346))
        self.assertEqual(turn_sample(581, -1), (1, 165, False, 49152))
        self.assertEqual(turn_sample(654, -1), (1, 164, True, 57342))
        self.assertEqual(turn_sample(661, -1), (1, 164, False, 0))

    def test_model_path(self):
        centre = (1312, 112, 960)
        for side in (-1, 1):
            room = path((256, 0, 352), side)
            town = path(centre, side)
            self.assertLess(check_path(room, town, centre, side), .001)
            with self.assertRaises(ValueError):
                check_path(room, town, centre, -side)
            for t, pos in ((574, town[573]), (661, town[660]),
                           (580, point(1312, 136, 976)), (600, point(math.nan, 136, 960))):
                changed = town.copy()
                changed[t] = pos
                with self.assertRaises(ValueError):
                    check_path(room, changed, centre, side)
