import unittest

import catalog
from check import validate_seats


class SeatTests(unittest.TestCase):
    def setUp(self):
        count = catalog.LAST - 0x2000 + 1
        self.items = bytearray(count * 30)
        self.indoor = bytearray(count * 5)
        self.index = 0x2D42 - 0x2000
        self.items[self.index * 30 + 17] = 20
        self.indoor[self.index * 5 + 3] = 9
        self.row = dict(item='2D42', kind=20, shape=0, height=9, seated_distance=9, model_offset=-7)

    def test_low_seat(self):
        validate_seats(self.items, self.indoor, [self.row])
        for rows in ([], [self.row, self.row], [dict(self.row, seated_distance=16)],
                     [dict(self.row, model_offset=0)], [dict(self.row, kind=19)]):
            with self.assertRaises(ValueError):
                validate_seats(self.items, self.indoor, rows)

    def test_default_height_is_signed(self):
        for raw in (0, 16, 255):
            self.indoor[self.index * 5 + 3] = raw
            row = dict(self.row, height=16, seated_distance=16, model_offset=0)
            validate_seats(self.items, self.indoor, [row])
