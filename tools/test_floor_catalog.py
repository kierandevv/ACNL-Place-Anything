"""Check that failed Display and pickup cannot pass as scene parity."""
import unittest

from compare_floor_catalog import check


def fixture():
    rows = [[0]*16 for _ in range(360)]
    for t, row in enumerate(rows):
        row[0] = 0x29df
        row[1] = t
        row[2] = 0x7ffe if 138 <= t <= 290 else row[0]
        row[3] = {15: 1024, 120: 1, 290: 2048}.get(t, 0)
        row[4] = 26 if 17 <= t < 233 else 37 if 292 <= t < 318 else 12
        if 138 <= t < 298:
            row[9] = 1
            row[5] = 0 if t < 184 else 1 if t == 184 else 2 if t <= 290 else 6
        row[7] = {165: 0x1000950, 291: 0x1000951}.get(t, 0)
    return rows


class FloorCatalogTest(unittest.TestCase):
    def test_control(self):
        self.assertEqual(check(fixture(), 290), '')

    def test_wrong_item_or_timing(self):
        for t, col, value, error in (
                (138, 2, 0x29df, 'inventory'), (291, 2, 0x29e0, 'inventory'),
                (120, 3, 0, 'inventory'), (290, 3, 0, 'inventory'),
                (150, 9, 2, 'lifetime'), (298, 9, 1, 'lifetime'),
                (184, 5, 0, 'phase'), (291, 5, 2, 'phase'),
                (211, 4, 12, 'pocket clip'), (317, 4, 12, 'pickup'),
                (165, 7, 0, 'growth sound'), (291, 7, 0, 'shrink sound')):
            with self.subTest(t=t, col=col):
                rows = fixture()
                rows[t][col] = value
                self.assertEqual(check(rows, 290), error)


if __name__ == '__main__':
    unittest.main()
