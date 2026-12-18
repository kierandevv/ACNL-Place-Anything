import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_switch_audio import compare, cold_rows, LOOPS, SPAN


@unittest.skipIf(np is None, 'Audio comparisons require NumPy')
class SwitchAudioTests(unittest.TestCase):
    def test_loop_follows_power(self):
        item = 0x2d66
        rows = [[0]*16 for _ in range(SPAN)]
        for t, r in enumerate(rows):
            r[0], r[2], r[13] = item, 0x7ffe, 2
            r[3] = r[8] = int(646 <= t < 836)
            if 647 <= t < 837:
                r[5], r[11] = 1, LOOPS[item]
        for t in (330, 1061, SPAN-1):
            rows[t][2] = item
        town = [r.copy() for r in rows]
        compare(rows, town, item, True)
        for t, field in ((530, 3), (530, 5), (640, 11), (646, 8), (647, 5), (836, 11)):
            town[t][field] ^= 1
            with self.assertRaises(ValueError):
                compare(rows, town, item, True)
            town[t][field] ^= 1

    def test_cold_powered_pickup(self):
        item = 0x2ff5
        rows = [[0]*16 for _ in range(1800)]
        for t, r in enumerate(rows):
            placed = t < 741
            r[0], r[2] = item, 0x7ffe if placed else item
            r[6] = (1 << (30+placed))-1
            r[8:11] = (1, 159, item) if placed else (0, 999, 0)
            if placed:
                r[4], r[5], r[11], r[12] = 1, 0x1010000, 1, LOOPS[item]
        rows[1560][7] = 8
        rows[-1][15] = 1560
        cold_rows(rows, 3, item)
        for field, mask in ((4, 1), (5, 1 << 16), (5, 1 << 24), (9, 1), (11, 1), (12, 1)):
            rows[630][field] ^= mask
            with self.assertRaises(ValueError):
                cold_rows(rows, 3, item)
            rows[630][field] ^= mask
