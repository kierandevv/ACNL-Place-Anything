"""Check that the eject comparison rejects silent failures and extra transfers."""
import unittest

from compare_eject import pair, touch_pair


class EjectTests(unittest.TestCase):
    def test_drag_away_and_retry(self):
        rows = []
        for tick in range(2200):
            row = [0]*16
            moved = tick >= 1229
            row[2] = 0x212b if moved else 0x7ffe
            row[5] = 0 if moved else 7
            row[8] = 8 if moved else 9
            row[11] = int(not moved)
            row[12] = 0x0c00212b if moved else 0
            row[14] = 6 if tick >= 1524 else 15
            rows.append(tuple(row))
        touch_pair(rows, rows, 'remove', 3)
        with self.assertRaises(ValueError):
            touch_pair(rows, rows, 'remove', 1)
        for tick in (929, 1229, 1400):
            bad = rows.copy()
            bad[tick] = rows[0 if tick >= 1229 else -1]
            with self.subTest(tick=tick), self.assertRaises(ValueError):
                touch_pair(bad, bad, 'remove', 3)

    def test_pair(self):
        rows = []
        for t in range(1900):
            entry = [0]*16
            entry[0] = 0x2c46
            entry[5] = 7 if t < 1149 else 0
            entry[8] = 9 if t < 1149 else 8
            entry[11] = int(t < 1149)
            entry[12] = 0 if t < 1149 else 0x0c00212b
            rows.append(tuple(entry))
        pair(rows, rows, 0, False, True)
        for column in (5, 8, 9, 10, 11, 12):
            changed = rows.copy()
            corrupt = list(rows[1149])
            corrupt[column] ^= 1
            changed[1149] = tuple(corrupt)
            with self.subTest(column=column):
                with self.assertRaises(ValueError):
                    pair(rows, changed, 0, False, True)
                if column != 5:
                    with self.assertRaises(ValueError):
                        pair(changed, changed, 0, False, True)
