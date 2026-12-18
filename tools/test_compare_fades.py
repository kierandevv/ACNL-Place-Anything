"""Guard against dropped ownership, stale handles and lost fade timing."""
import unittest

from compare_fades import (NONE, NORMAL, QUIET, after_conversation, check_reaches, compare,
                           conversation, groups, nearby, playback, rapid_input)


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

    def test_press_dispatch(self):
        house = [[0]*16 for _ in range(290)]
        for tick in range(279, 290):
            house[tick][14] = 6 if tick <= 280 else 98 if tick <= 285 else 15
        town = [row[:] for row in house]
        town[280][3] = 0x00800000
        town[281][8] = 6
        for tick in range(280, 285):
            town[tick][11] = 1
            town[tick+1][14] = 196
        self.assertEqual(check_reaches(house, town), 1)
        for tick, field, value, error in ((280, 11, 0, 'Input'), (280, 3, 0, 'approach'),
                                          (281, 8, 1, 'Missed'), (282, 8, 6, 'Unexpected'),
                                          (282, 14, 15, 'Action')):
            with self.subTest(error=error):
                before = town[tick][field]
                town[tick][field] = value
                with self.assertRaisesRegex(ValueError, error):
                    check_reaches(house, town)
                town[tick][field] = before

    def test_nearby_retry(self):
        rows = [[0]*16 for _ in range(1000)]
        rows[485][3] = 0x00800000
        rows[485][9] = 613
        rows[485][11] = rows[880][11] = 1
        rows[880][9] = 16051
        for row in rows[485:881]:
            row[14] = 6
        rows[881][8] = 6
        rows[881][14] = rows[882][14] = 196
        rows[883][14] = 15
        nearby(rows, 'B', True)
        rows[486][8] = 2
        with self.assertRaisesRegex(ValueError, 'blocked'):
            nearby(rows, 'B', True)
        rows[486][8] = rows[881][8] = 0
        with self.assertRaisesRegex(ValueError, 'Failed reach'):
            nearby(rows, 'B', True)

    def test_dialogue_owns_press(self):
        rows = [[0]*16 for _ in range(576)]
        rows[485][11], rows[485][14] = 1, 6
        for row in rows[486:]:
            row[14], row[4] = 15, NONE
        conversation(rows)
        for field, value in ((8, 6), (14, 196), (4, 0), (7, 42)):
            before = rows[487][field]
            rows[487][field] = value
            with self.assertRaisesRegex(ValueError, 'interference'):
                conversation(rows)
            rows[487][field] = before

    def test_recover_after_dialogue(self):
        rows = [[0]*16 for _ in range(900)]
        rows[600][1], rows[600][14] = 600, 6
        rows[720][9], rows[720][11], rows[720][14] = 9000, 1, 6
        rows[721][8] = 6
        rows[721][14] = rows[722][14] = 196
        rows[723][14] = rows[833][14] = 15
        rows[810][11], rows[834][14] = 2, 6
        for row in rows[798:]:
            row[5], row[7] = 7, 1
        after_conversation(rows)
        for tick, field in ((610, 8), (810, 11), (721, 8), (890, 7)):
            before = rows[tick][field]
            rows[tick][field] = 0 if before else 2
            with self.assertRaises(ValueError):
                after_conversation(rows)
            rows[tick][field] = before
