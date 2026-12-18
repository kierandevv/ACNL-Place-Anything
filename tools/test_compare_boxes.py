import unittest

from box_saves import FIRST, stack_rows
from compare_boxes import capacity, cluster, handoff, restart, stage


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

    def test_restored_table(self):
        rows = [[0]*16 for _ in range(2200)]
        for t, row in enumerate(rows):
            row[0] = FIRST
            row[2] = row[3] = 0x7ffe
            row[6] = 0 if 600 <= t < 820 else 0xffffffff
            row[8:11] = 1, 158, FIRST
            row[11] = 999 if not row[6] else 1 if t < 1046 else 2 if t < 1077 else 3
            row[12] = 0xffffffff
            if t >= 1077:
                row[4], row[5], row[12], row[13] = 2, 1, 0, t-1077
        rows[1960][7] = 8
        rows[-1][15] = 1960
        stack_rows(rows, FIRST, 1)
        for t, field in ((400, 2), (750, 6), (950, 9), (1046, 11), (1077, 5),
                         (1100, 12), (1390, 13), (1960, 7)):
            rows[t][field] ^= 1
            with self.assertRaises(ValueError):
                stack_rows(rows, FIRST, 1)
            rows[t][field] ^= 1

    def test_handoff(self):
        rows = [[0]*16 for _ in range(2500)]
        for r in rows:
            r[0], r[2] = FIRST, 0x7ffe
        for t, slot, song in ((1077, 6, 0), (1317, 11, 90), (1557, 6, 0), (1797, 11, 90)):
            for r in rows[t:t+209]:
                r[slot:slot+5] = 3, 2, 100, song, 0
        rows[2071][2] = FIRST+90
        town = [r.copy() for r in rows]
        handoff(rows, town, FIRST, FIRST+90, False)
        for t, j in ((1317, 8), (1556, 11), (1797, 15), (2071, 2)):
            town[t][j] ^= 1
            with self.assertRaises(ValueError):
                handoff(rows, town, FIRST, FIRST+90, False)
            town[t][j] ^= 1

    def test_capacity(self):
        rows = [[0]*16 for _ in range(1540)]
        for t, row in enumerate(rows):
            row[11] = 1
            if 350 <= t < 720 or t >= 1400:
                row[0] = row[4] = row[8] = 12
                row[9], row[10], row[12] = 1, 0xfff, 76488
        rows[1023][12] = 760520
        self.assertEqual(capacity(rows), 1)
        for t, j in ((500, 9), (1023, 12), (1450, 8), (1450, 10)):
            rows[t][j] ^= 1
            with self.assertRaises(ValueError):
                capacity(rows)
            rows[t][j] ^= 1
