import struct
import unittest

from compare_four_cell import SPAN, turn_sample, verify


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
    def test_turn_timing_and_reversal(self):
        self.assertEqual(turn_sample(565), (0x10000001, 159, False, 0))
        self.assertEqual(turn_sample(566), (0x10000001, 159, True, 0))
        self.assertEqual(turn_sample(574), (1, 164, True, 8190))
        self.assertEqual(turn_sample(581), (1, 164, False, 16384))
        self.assertEqual(turn_sample(654), (1, 165, True, 8194))
        self.assertEqual(turn_sample(661), (1, 165, False, 0))
        self.assertEqual(turn_sample(674), (0, 12, False, 0))

    def test_independent_turn_requires_stationary_support(self):
        rows = fixture()
        angles = [(0,)*16]*SPAN
        for t in range(520, 710):
            held, clip, moving, yaw = turn_sample(t)
            held |= 512 if held else 0
            r = list(rows[t])
            r[3:5] = held, clip
            r[6] = 2+int(moving)
            r[15] = 32768
            rows[t] = tuple(r)
            angles[t] = struct.unpack('<16I', struct.pack(
                '<5I3f3I3f2I', r[0], t, 0, yaw, yaw, 1296, 112, 1007,
                196, held, clip, 0, 24, 0, 32768, 0))
        args = rows, 0x29f0, (1312, 112, 960), 24
        verify(*args, angles=angles, independent=True, modifier=True)
        for field in (2, 3, 4, 5, 11, 15):
            with self.subTest(field=field):
                changed = angles.copy()
                row = list(changed[574])
                row[field] ^= 1
                changed[574] = tuple(row)
                with self.assertRaises(ValueError):
                    verify(*args, angles=changed, independent=True, modifier=True)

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
