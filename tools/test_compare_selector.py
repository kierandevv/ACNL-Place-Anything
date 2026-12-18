"""Playback comparisons must catch stale prompts and early registration."""
import unittest

from compare_selector import (EMPTY, check_reach, full_shuffle, guide, paging, registration, restart,
                              shuffle, touch_timing, two_players)


class SelectorChecks(unittest.TestCase):
    def test_prompt_before_and_after_switch(self):
        rows = [[0]*16 for _ in range(2100)]
        change = 1000
        rows[800][4:6] = [0, 7]
        for t in range(change, len(rows)):
            row = rows[t]
            row[3] = change
            row[2] = 0x212b if t >= change+209 else EMPTY
            row[4:6] = [3, 7]
            row[8] = 8 if t >= change+209 else 9
            row[13] = 4
        rows = list(map(tuple, rows))
        shuffle(rows, 3)
        with self.assertRaises(ValueError):
            shuffle(rows, 2)

    def test_touch_drag_and_gain(self):
        rows = [[0]*16 for _ in range(4280)]
        rows[1418][4] = 3
        rows[1700][5] = 7
        rows[1906][5] = 8
        rows[2147][5] = 1
        rows[3203][14], rows[3204][14] = 15, 6
        rows[3204][15] = 0x1000867
        touch_timing(rows, rows, True)
        for tick, field in ((440, 5), (1418, 4), (1906, 7), (3204, 12), (3204, 15)):
            other = rows.copy()
            other[tick] = rows[tick].copy()
            other[tick][field] = 0x3f800000
            with self.subTest(tick=tick, field=field), self.assertRaises(ValueError):
                touch_timing(rows, other, True)

    def test_full_shuffle(self):
        rows = [[0]*16 for _ in range(3080)]
        for t, row in enumerate(rows):
            row[2] = 0x2c46 if t < 1938 else EMPTY if t < 2251 else 0x2cfe
            row[4] = 0xffffffff
            row[6] = 0x7fffffff
            row[8] = 9
            row[9] = EMPTY
            if t < 2251:
                row[4:6] = [3, 7]
                row[7], row[9], row[12], row[13], row[15] = 123, 0x2cfe, 9, 1, 4
        rows[931][14], rows[1112][14] = 41, 6
        rows[2250][6], rows[2650][6] = 0xffffffff, 0
        full_shuffle(list(map(tuple, rows)), False)
        for tick, col in ((931, 2), (932, 7), (950, 12), (1800, 13), (2251, 15), (3050, 5)):
            rows[tick][col] ^= 1
            with self.subTest(tick=tick, col=col), self.assertRaises(ValueError):
                full_shuffle(list(map(tuple, rows)), False)
            rows[tick][col] ^= 1

    def test_pair_keeps_source_then_stops(self):
        rows = [[0]*16 for _ in range(2240)]
        for tick, row in enumerate(rows):
            row[7] = 0xffffffff
            if 913 <= tick < 1701:
                row[7:10] = [0, 0x2c46, 4]
                row[11:13] = [7, 42]
            if 1701 <= tick < 1707:
                row[11] = 8
            if tick >= 1694:
                row[15] = 0x2c46
        self.assertEqual(two_players(rows, rows, False, True, True), [])
        for tick, field in ((1223, 9), (1300, 12), (1694, 15), (1701, 11), (1800, 12)):
            changed = rows.copy()
            changed[tick] = rows[tick].copy()
            changed[tick][field] ^= 1
            with self.subTest(tick=tick, field=field), self.assertRaises(ValueError):
                two_players(rows, changed, False, True, True)

    def test_stereo_reach(self):
        house = [[0]*16 for _ in range(150)]
        town = [[0]*16 for _ in range(150)]
        for t, (a, b) in enumerate(zip(house, town)):
            a[14] = 98 if 1 <= t < 18 else 15 if 18 <= t < 114 else 6
            b[14] = 196 if a[14] == 98 else a[14]
            a[2] = b[2] = 159 if 2 <= t < 19 else 12
            a[3] = 98 if 21 <= t < 113 else 0
            b[4], b[5] = 0x44840000, 0x44200000
        check_reach(house, town, 17)
        for tick, col in ((18, 14), (17, 2), (20, 4), (19, 6), (114, 14)):
            town[tick][col] ^= 1
            with self.subTest(tick=tick, col=col), self.assertRaises(ValueError):
                check_reach(house, town, 17)
            town[tick][col] ^= 1

    def test_guide(self):
        rows = [(0,)*16]*900
        for tick, col in ((286, 14), (305, 13), (320, 4), (455, 7), (560, 8), (784, 14)):
            town = rows.copy()
            town[tick] = tuple(int(i == col) for i in range(16))
            with self.subTest(tick=tick), self.assertRaises(ValueError):
                guide(rows, town)

    def test_restart_and_streaming(self):
        rows = []
        for t in range(2300):
            live = t < 1150 or t >= 1650
            audio = (3, 7, 0xffffffff, 1) if live else (0xffffffff, 0, 0, 0)
            action = 15 if 557 <= t < 924 else 6
            rows.append((0x2cfe, t, EMPTY, 0, *audio, 9, 0, 0, 1, 0, 0x2cfe, action, 4))
        restart(rows, 0x2cfe, 3)
        for t, col in ((34, 6), (557, 14), (1300, 7), (1400, 15),
                       (1650, 2), (1684, 4), (2299, 8)):
            changed = rows.copy()
            row = list(rows[t])
            row[col] ^= 1
            changed[t] = tuple(row)
            with self.subTest(t=t, col=col), self.assertRaises(ValueError):
                restart(changed, 0x2cfe, 3)

    def test_registration(self):
        rows = [[0]*16 for _ in range(2100)]
        rows[1295][2] = 0x212c
        rows[1296][2] = EMPTY
        rows[1296][8] = 11
        rows[1400][4:6] = [1, 7]
        rows[1400][13] = 2
        rows[1799][14] = 6
        rows = list(map(tuple, rows))
        registration(rows, rows)
        for col in (2, 4, 5, 7, 8, 14, 15):
            changed = rows.copy()
            changed[1299] = list(rows[1299])
            changed[1299][col] ^= 1
            with self.subTest(field=col):
                with self.assertRaises(ValueError):
                    registration(rows, changed)

    def test_empty_row_must_not_swallow_next_tap(self):
        rows = [[0]*16 for _ in range(1900)]
        rows[790][4:6] = [1, 7]
        rows[790][13] = 2
        with self.assertRaises(ValueError):
            paging(list(map(tuple, rows)), 0)
