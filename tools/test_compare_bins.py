import unittest

from compare_bins import EMPTY, HOLDS, changed, compare, disposal, taps


class BinTest(unittest.TestCase):
    def test_grab_and_tap(self):
        rows = [[0x2bf5, t, EMPTY] + [0]*13 for t in range(2720)]
        for k, hold in enumerate(HOLDS):
            start = 280 + 192*k
            for i, row in enumerate(rows[start:start+180]):
                row[7] = int(i < hold)
                row[13], row[14] = 2, 6
                if hold == 18:
                    continue
                reach = max(2, hold)
                row[8] = int(reach+1 <= i < 116)
                row[3] = 42 if reach+4 <= i < 116 else 0
                row[9] = 0x1000463 if i == reach+3 else 0
        rows[2601][2], rows[-1][14] = 0x2bf5, 6
        taps(rows)
        for tick, field, value in ((286, 3, 0), (2400, 3, 42), (2562, 13, 4),
                                   (285, 9, 0), (2601, 2, EMPTY)):
            before = rows[tick][field]
            rows[tick][field] = value
            with self.assertRaises(ValueError):
                taps(rows)
            rows[tick][field] = before

    def test_full_pockets(self):
        rows = [[0x2bf8, t, 0x2c46] + [0]*13 for t in range(800)]
        for t, row in enumerate(rows):
            row[3] = 42 if 289 <= t < 442 else 0
            row[4] = 0x2bc7 if t < 442 else EMPTY if t < 701 else 0x2bf8
            row[5] = 0x29e0 if t < 442 else EMPTY
            if 431 <= t < 442:
                row[10:12] = [0xc000, 1]
        rows[-1][13:15] = [2, 6]
        disposal(rows, True)
        for t, field, value in ((430, 4, EMPTY), (431, 10, 0xc008),
                                (442, 6, 1), (701, 2, 0x2bf8), (701, 4, EMPTY)):
            before = rows[t][field]
            rows[t][field] = value
            with self.assertRaises(ValueError):
                disposal(rows, True)
            rows[t][field] = before

    def test_cue_onset_and_release(self):
        house = [[0x2bf5, t] + [0]*14 for t in range(300)]
        house[290][9] = house[291][9] = 17
        town = [row[:] for row in house]
        town[292][9] = 17
        self.assertEqual(compare(house, town), [("2BF5", 292, 0, 17)])
        town[293][9] = 17
        self.assertEqual(len(compare(house, town)), 2)
        town[293][9] = town[290][9] = 0
        with self.assertRaisesRegex(ValueError, 'Cue'):
            compare(house, town)

    def test_stale_mask_rejects_both_items(self):
        rows = [[0x2bf5, t, EMPTY] + [0]*13 for t in range(800)]
        for t, row in enumerate(rows):
            row[4:7] = [0x2bc7, 0x29e0, int(435 <= t < 507)]
            if 431 <= t < 442:
                row[10:12] = [0xc000, 1]
            if t >= 701:
                row[2] = 0x2bf5
        rows[-1][13:15] = [2, 6]
        changed(rows, True)
        rows[442][4] = EMPTY
        with self.assertRaisesRegex(ValueError, 'Stale'):
            changed(rows, True)
