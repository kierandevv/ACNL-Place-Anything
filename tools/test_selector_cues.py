import unittest

from check_selector_cues import check, transfer


def trace():
    rows = [[0]*64 for _ in range(1300)]
    for t, row in enumerate(rows):
        row[3] = t
    for t, sound in ((305, 0x4f7), (431, 0x4f9), (436, 0x4fa), (1101, 0x392)):
        rows[t][16:18] = [1, sound]
    return rows


class SelectorCues(unittest.TestCase):
    def test_tail_reported(self):
        town = trace()
        town[432][16:18] = [1, 0x4f9]
        self.assertEqual(check(trace(), town), (4, 1))

    def test_silent_pair(self):
        rows = trace()
        rows[305][16] = 0
        with self.assertRaises(ValueError):
            check(rows, rows)

    def test_moved_attack(self):
        town = trace()
        town[431][16] = 0
        town[432][16:18] = [1, 0x4f9]
        with self.assertRaises(ValueError):
            check(trace(), town)

    def test_missing_release_or_wrong_input(self):
        for index, value in ((16, 0), (63, 1)):
            town = trace()
            town[436][index] = value
            with self.assertRaises(ValueError):
                check(trace(), town)

    def test_registration_interval(self):
        rows = trace()
        for t, r in enumerate(rows):
            r[57:59] = [0x2136, 0x7f] if t < 726 else [0x7ffe, 0x87f]
        for t, sound in ((706, 0x4f8), (1061, 0x392)):
            rows[t][16:18] = [1, sound]
        transfer(rows, 2)
        for t, field in ((725, 57), (726, 58), (1100, 57)):
            saved = rows[t][field]
            rows[t][field] = 0
            with self.assertRaises(ValueError):
                transfer(rows, 2)
            rows[t][field] = saved
