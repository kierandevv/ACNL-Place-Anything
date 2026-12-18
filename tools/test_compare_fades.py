"""Guard against dropped ownership, stale handles and lost fade timing."""
import unittest

from compare_fades import NONE, NORMAL, QUIET, compare, groups, playback, rapid_input


class FadeTest(unittest.TestCase):
    def test_group_interruption(self):
        rows = []
        for tick in range(3200):
            far = 1244 <= tick < 1630 or 1990 <= tick < 2480 or tick >= 2720
            moved = tick >= 2277
            playing = moved == far
            rows.append((2736 if far else 1296, tick, 0x7ffe, 0, 0 if playing else NONE,
                         7 if playing else 0, 1, int(playing), 0x2c46, 0x2cfe,
                         int(not moved), int(moved), 0 if playing else NONE, 0,
                         15 if tick == 1200 else 6, QUIET if playing else NORMAL))
        groups(rows, 'B', True)
        for field, tick, bad in ((10, 1246, 0), (11, 1246, 1), (7, 1500, 123),
                                 (15, 1500, QUIET), (6, 1750, 0), (12, 1750, 38)):
            with self.subTest(field=field):
                before = rows[tick]
                rows[tick] = before[:field] + (bad,) + before[field+1:]
                with self.assertRaises(ValueError):
                    groups(rows, 'B', True)
                rows[tick] = before

    def test_no_stale_shuffle(self):
        row = [0]*16
        row[4], row[12], row[15] = NONE, NONE, NORMAL
        playback(row, 0)
        row[13] = 1
        with self.assertRaisesRegex(ValueError, 'Stale'):
            playback(row, 0)

    def test_back_window_and_queued_close(self):
        rows = [[0]*16 for _ in range(4140)]
        for trial in range(8):
            start = 400 + 450*trial
            sample = rows[start+80]
            sample[5], sample[7] = 7, 1
            sample[14] = 6 if trial in (0, 6, 7) else 15
            rows[start+260][4] = NONE
        rapid_input(rows, 826, 'B')
        for trial in (0, 1, 5, 6):
            row = rows[480+450*trial]
            row[14] = 6 if row[14] == 15 else 15
            with self.assertRaisesRegex(ValueError, 'response'):
                rapid_input(rows, 826, 'B')
            row[14] = 6 if row[14] == 15 else 15

    def test_reach_translation_preserves_duration(self):
        house = [[0]*16 for _ in range(600)]
        house[410][14] = 98
        house[455][5] = 7
        town = [row[:] for row in house]
        town[410][14] = 196
        compare(house, town, 817, 'A')
        town[411][14] = 196
        with self.assertRaisesRegex(ValueError, 'Action at 411'):
            compare(house, town, 817, 'A')
