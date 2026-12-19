import unittest

from check_slide_banks import banks, CHECKS


class SlideBankTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for tick in CHECKS:
            pressure = 100 <= tick < 330
            mask = 0 if not tick else 127 if pressure else 255
            self.rows.append([1, tick, 7, 0, mask, mask, 0, mask, 8, 128, 103732,
                              407004 if pressure else 902636, 0, int(pressure), 0, 1])

    def test_retry_and_release(self):
        self.assertEqual(banks(self.rows, 'Y', 1, False), [0, 255, 8, 128, 103732, 902636])
        for index, field, bad in ((0, 8, 7), (1, 11, 500000), (2, 13, 0), (3, 9, 0),
                                  (4, 4, 255), (5, 5, 127), (6, 6, 128), (7, 14, 8)):
            with self.subTest(index=index, field=field):
                rows = [row.copy() for row in self.rows]
                rows[index][field] = bad
                with self.assertRaises(ValueError):
                    banks(rows, 'Y', 1, False)

    def test_missing_bank_only_allowed_in_control(self):
        for row in self.rows:
            row[8] = 7
            if row[1] >= 350:
                row[4] = row[5] = row[7] = 127
        banks(self.rows, 'Y', 1, True)
        for row in self.rows:
            row[8] = 8
        with self.assertRaisesRegex(ValueError, 'Bank schedule'):
            banks(self.rows, 'Y', 1, False)
