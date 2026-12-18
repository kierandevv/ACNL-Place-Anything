"""Check that the eject comparison rejects silent failures and extra transfers."""
import unittest

from compare_eject import pair


class EjectTests(unittest.TestCase):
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
