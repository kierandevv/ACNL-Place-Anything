"""Playback comparisons must catch stale prompts and early registration."""
import unittest

from compare_selector import EMPTY, paging, registration, shuffle


class SelectorChecks(unittest.TestCase):
    def test_prompt_before_and_after_switch(self):
        rows = [[0]*16 for _ in range(2100)]
        change = 1000
        rows[800][4:6] = [0, 7]
        for t in range(change, len(rows)):
            row = rows[t]
            row[3] = change
            row[2] = 0x212b if t >= change+209 else EMPTY
            row[4:6] = [3, 7]
            row[8] = 8 if t >= change+209 else 9
            row[13] = 4
        rows = list(map(tuple, rows))
        shuffle(rows, 3)
        with self.assertRaises(ValueError):
            shuffle(rows, 2)

    def test_registration(self):
        rows = [[0]*16 for _ in range(2100)]
        rows[1295][2] = 0x212c
        rows[1296][2] = EMPTY
        rows[1296][8] = 11
        rows[1400][4:6] = [1, 7]
        rows[1400][13] = 2
        rows[1799][14] = 6
        rows = list(map(tuple, rows))
        registration(rows, rows)
        for col in (2, 4, 5, 7, 8, 14, 15):
            changed = rows.copy()
            changed[1299] = list(rows[1299])
            changed[1299][col] ^= 1
            with self.subTest(field=col):
                with self.assertRaises(ValueError):
                    registration(rows, changed)

    def test_empty_row_must_not_swallow_next_tap(self):
        rows = [[0]*16 for _ in range(1900)]
        rows[790][4:6] = [1, 7]
        rows[790][13] = 2
        with self.assertRaises(ValueError):
            paging(list(map(tuple, rows)), 0)
