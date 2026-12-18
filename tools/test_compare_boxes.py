import unittest

from compare_boxes import FIRST, cluster, restart, stage


class BoxTests(unittest.TestCase):
    def test_wrong_song(self):
        rows = [[0]*16 for _ in range(2740)]
        for t, row in enumerate(rows):
            row[1] = t
            if 350 <= t < 1800 or t >= 2500:
                row[0] = row[2] = row[4] = row[6] = 12
                row[10] = 4095
            if 360 <= t < 1800:
                index, dt = divmod(t-360, 120)
                row[8] = FIRST+index
                row[9] = 2 + sum(dt >= limit for limit in (31, 70, 101))
                row[12] = (0, 2, 3, 3)[row[9]-2]
                row[13] = index if row[12] else 0xffffffff
                row[14] = 42 if row[12] else 0
                row[15] = max(0, min(dt-31, 39))
        self.assertEqual(cluster(rows), set(range(12)))
        for field in (8, 9, 12, 13, 14, 15):
            rows[415][field] ^= 42
            with self.assertRaises(ValueError):
                cluster(rows)
            rows[415][field] ^= 42

    def test_disposal(self):
        rows = [(32, i, 32, 0, 91, 11, 102, 1234, i, 2, 0xffffffff) for i in range(7)]
        stage(rows)
        rows[5] = rows[4]
        with self.assertRaises(ValueError):
            stage(rows)

    def test_restart(self):
        rows = [[0]*16 for _ in range(4200)]
        for begin, end, phase in ((630, 646, 1), (646, 677, 2), (677, 3438, 3),
                                  (3438, 3469, 0), (3469, 3686, 1), (3686, 3717, 2),
                                  (3717, 4040, 3)):
            for t in range(begin, end):
                row = rows[t]
                row[0], row[2], row[8] = FIRST, 0x7ffe, phase
                if phase == 3:
                    row[4], row[5], row[10] = 2, 42, t-begin
                else:
                    row[9] = 0xffffffff
        rows[4041][2] = rows[-1][2] = FIRST
        restart(rows, FIRST)
        rows[3438][8] = 3
        with self.assertRaises(ValueError):
            restart(rows, FIRST)
