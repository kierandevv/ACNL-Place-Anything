"""Regression checks for scripted service input and capture comparisons."""
import unittest

from compare_dialogue import EMPTY, HOLDS, compare, opening, stone_response, wish_response


def phone(town):
    rows = [[0] * 16 for _ in range(3520)]
    for t, row in enumerate(rows):
        row[0], row[1], row[2] = 0x2ca1, t, EMPTY if 500 <= t <= 3370 else 0x2ca1
        row[12:15] = [12, 2, 6]
    for i, length in enumerate(HOLDS):
        start = 640 + i * 540
        for offset in range(length):
            rows[start + offset][7] = 1
        end = 20 if length == 18 else max(2, length) + 1
        for offset in range(1, end):
            rows[start + offset][14] = 196 if town else 98
        for offset in range(2, end + 1):
            rows[start + offset][12] = 159
        if length < 18:
            for offset in range(end, 200):
                rows[start + offset][14] = 15
            tick, cue = opening(0x2ca1, length)
            rows[start + tick][6] = cue
    return rows


class DialogueTests(unittest.TestCase):
    def setUp(self):
        self.house, self.town = phone(False), phone(True)

    def test_release(self):
        self.assertEqual(compare(self.house, self.town), {})
        self.town[645][6] = 0x10008a0
        self.assertEqual(compare(self.house, self.town), {'handle': 1})

    def test_missed_service(self):
        for t in (1720 + 13, 2260 + 18):
            with self.subTest(t=t), self.assertRaisesRegex(ValueError, 'handoff'):
                rows = phone(True)
                rows[t][14] = 6
                compare(self.house, rows)

    def test_stone_response(self):
        for offset, row in enumerate(self.house[640:1180]):
            row[6] = 0x1000128 if offset == 7 else 0
            row[4] = int(7 <= offset < 38)
            row[8] = int(4 <= offset < 200)
            row[10] = 0 if 38 <= offset < 200 else 0xffffffff
        self.assertEqual(stone_response(self.house, 640, 1), 0)
        self.house[647][6] = 0
        with self.assertRaisesRegex(ValueError, 'bounce'):
            stone_response(self.house, 640, 1)

    def test_wish_countdown(self):
        for offset, row in enumerate(self.house[640:1180]):
            row[6] = 0x1000948 if 5 <= offset < 22 else 0
            row[5] = sum(offset >= i for i in (4, 5, 23, 24, 184, 200)) % 6
            row[4] = 199-offset if 184 <= offset < 200 else 0
        self.assertEqual(wish_response(self.house, 640, 1), 200)
        self.house[825][4] = 0
        with self.assertRaisesRegex(ValueError, 'countdown'):
            wish_response(self.house, 640, 1)

    def test_grab(self):
        self.town[2819][14] = 15
        with self.assertRaisesRegex(ValueError, 'grab'):
            compare(self.house, self.town)

    def test_pickup(self):
        self.town[3371][2] = EMPTY
        with self.assertRaisesRegex(ValueError, 'pickup'):
            compare(self.house, self.town)

    def test_missing_cue(self):
        self.town[644][6] = 0
        with self.assertRaisesRegex(ValueError, 'sound'):
            compare(self.house, self.town)

    def test_early_close(self):
        self.town[839][14] = 6
        self.assertEqual(compare(self.house, self.town), {'action': 1})


if __name__ == '__main__':
    unittest.main()
