import struct
import unittest

from check_floor_poses import check_pose, references


class FloorPoses(unittest.TestCase):
    def test_opening(self):
        rows = [[0]*16 for _ in range(1660)]
        for t, row in enumerate(rows):
            row[8:14] = [0x2a96, 8, 1 if t < 326 else 2 if t < 351 else 3,
                         1 if t < 326 else 2, 2, 0]
            row[14:16] = struct.unpack('<II', struct.pack('<ff', 1296 if t < 281 else 1328, 912))
        refs = references()
        self.assertEqual(check_pose(list(map(tuple, rows)), 0, 0x2a96, 1, refs), 25)
        for t, field, value in ((250, 10, 3), (326, 11, 1), (350, 10, 3), (700, 14, 0)):
            old = rows[t][field]
            rows[t][field] = value
            with self.assertRaises(ValueError):
                check_pose(list(map(tuple, rows)), 0, 0x2a96, 1, refs)
            rows[t][field] = old
