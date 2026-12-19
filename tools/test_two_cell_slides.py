import struct
import unittest

from compare_two_cell_slides import expected, travel


def fixture(x, y, z, independent):
    rows = []
    for t in range(980):
        row = [0]*16
        shift = int(597 <= t < 757 or t >= 917)*32
        row[2:5] = struct.unpack('<3I', struct.pack('<3f', x-16, y, z+47-(0 if independent else shift)))
        row[10:13] = struct.unpack('<3I', struct.pack('<3f', x, y+24, z+16-shift))
        rows.append(row)
    return rows


class SlideTests(unittest.TestCase):
    def test_grip_and_walk(self):
        self.assertEqual(expected(567, True, True, True), (0x40000201, 159, 2))
        self.assertEqual(expected(569, True, True, True), (0x40000201, 162, 2))
        self.assertEqual(expected(575, True, True, True), (0x40000201, 159, 2))
        self.assertEqual(expected(575, True, False, False), (0x40000001, 163, 4))
        self.assertEqual(expected(735, True, False, False), (0x80000001, 161, 5))
        self.assertEqual(expected(1012, True, True, True), (2048, 167, 2))
        self.assertEqual(expected(1012, False, True, True), (2048, 166, 2))

    def test_travel_checks_both_endpoints_and_player(self):
        centre = (1312, 112, 960)
        room = fixture(256, 0, 352, False)
        town = fixture(*centre, True)
        self.assertEqual(travel(room, town, centre, True, True), 0)
        with self.assertRaises(ValueError):
            travel(room, town, centre, True, False)
        for t, field in ((580, 2), (597, 12), (757, 12), (917, 11)):
            changed = town[t][field]
            town[t][field] = 0
            with self.assertRaises(ValueError):
                travel(room, town, centre, True, True)
            town[t][field] = changed
        # Identical stalled endpoints in both scenes must still fail.
        room[597], town[597] = room[596], town[596]
        with self.assertRaises(ValueError):
            travel(room, town, centre, True, True)
