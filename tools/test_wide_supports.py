import unittest

from check_wide_supports import check_pickup, phase, spaces


class WideSupportTests(unittest.TestCase):
    def test_all_first_slots(self):
        for i in range(16):
            self.assertEqual(spaces(i), 65535 ^ ((1 << i)-1))
            self.assertEqual(spaces(i+16), 1 << i)
        self.assertEqual(spaces(33), 0x1402)

    def test_pickup_is_exact_and_preserves_fillers(self):
        rows = [[0]*32 for _ in range(940)]
        for t, row in enumerate(rows):
            row[30] = 2 if 841 <= t < 920 else 0
            row[31] = 2 if 704 <= t < 790 else 0
            row[8] = 0xebfd | ((0x1402 ^ (row[30] | row[31])) << 16)
        check_pickup(rows, 0x1402)
        for t, word, wrong in ((704, 31, 4096), (790, 31, 2), (841, 30, 6), (920, 8, 0)):
            original = rows[t][word]
            rows[t][word] = wrong
            with self.assertRaises(ValueError):
                check_pickup(rows, 0x1402)
            rows[t][word] = original

    def test_lifetime(self):
        self.assertEqual([phase(t, 306) for t in (-1, 0, 45, 46, 47, 305, 306, 312, 313)],
                         [None, 0, 0, 1, 2, 2, 6, 6, None])
