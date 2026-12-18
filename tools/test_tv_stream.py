import unittest

from compare_tv_stream import check, SIZE


class TelevisionTest(unittest.TestCase):
    def test_power_and_return(self):
        rows = [[0]*16 for _ in range(SIZE)]
        item = 0x2f28
        for t, r in enumerate(rows):
            r[0], r[2] = item, 0x7ffe
            if 520 <= t < 700:
                r[7], r[9] = 7, 1
        rows[260][2] = item
        for first, tap, state in ((1104, 1450, 0), (2054, 2400, 1), (3004, 3400, 0)):
            for t in range(first, tap+150):
                r = rows[t]
                r[7], r[9], r[12], r[15] = 7, 1, 2 if t > first else 0, int(tap <= t < tap+5)
                r[3] = r[5] = r[6] = state ^ int(t >= tap+6)
        rows[3752][4] = 37
        rows[3762][2] = rows[-1][2] = item
        check(list(map(tuple, rows)), item, False)
        for t, k in ((900, 9), (1104, 5), (1105, 3), (1456, 6), (2055, 3),
                     (2405, 3), (3004, 6), (3406, 9), (3752, 4), (3762, 2)):
            rows[t][k] ^= 1
            with self.subTest(t=t, field=k), self.assertRaises(ValueError):
                check(list(map(tuple, rows)), item, False)
            rows[t][k] ^= 1
