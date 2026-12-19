import struct
import unittest

from compare_four_cell import SPAN, verify


def fixture():
    rows = [[0]*16 for _ in range(SPAN)]
    for start, key in ((15, 1024), (120, 1), (210, 2), (275, 1024), (380, 1),
                       (470, 2), (710, 2048), (840, 2048)):
        for row in rows[start:start+4]:
            row[3] = key
    for t, row in enumerate(rows):
        row[0], row[1] = 0x29f0, t
        row[4] = 166 if 712 <= t < 742 else 37 if 842 <= t < 868 else 12
        row[5:7] = 999, 999
    for start, end, item in ((0, 138, 0x29f0), (260, 398, 0x2e71),
                             (714, 800, 0x2e71), (841, SPAN, 0x29f0)):
        for row in rows[start:end]:
            row[2] = item
    for j, start, end, height in ((0, 138, 848, 112), (1, 398, 721, 136)):
        xyz = struct.unpack('<3I', struct.pack('<3f', 1312, height, 960))
        for t in range(start, end):
            row = rows[t]
            row[5+j] = 6 if t >= end-7 else min(2, max(0, t-start-45))
            row[7+j] = 1+j
            row[9+j*3:12+j*3] = xyz
    return [tuple(row[:2]+[row[2] or 0x7ffe]+row[3:]) for row in rows]


class FourCellTests(unittest.TestCase):
    def test_pickup_and_attachment(self):
        rows = fixture()
        args = 0x29f0, (1312, 112, 960), 24
        verify(rows, *args)
        for tick, field, value in ((398, 8, 0), (490, 12, 0), (500, 13, 0),
                                   (711, 2, 0x2e71), (712, 4, 37), (714, 7, 0),
                                   (720, 6, 999), (721, 8, 2), (847, 5, 999)):
            with self.subTest(tick=tick, field=field):
                row = rows[tick]
                changed = rows.copy()
                changed[tick] = row[:field]+(value,)+row[field+1:]
                with self.assertRaises(ValueError):
                    verify(changed, *args)
