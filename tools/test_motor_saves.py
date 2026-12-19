import unittest

from check_motor_saves import EMPTY, check_trace


class MotorSaves(unittest.TestCase):
    def test_front_only_rotated_motor(self):
        for turn in (1, 3):
            rows = []
            for t in range(1640):
                clip = 159 if 802 <= t < 808 else 12
                rows.append([0x2c2a, t, EMPTY, 3 | (turn << 18), clip, 0, 0, 0,
                             0x0c001e28 | (turn << 16), 4, 159, 0x2c2a,
                             2, 0, 1400 if t >= 1400 else 0,
                             8 if t == 1400 else int(800 <= t < 805)])
            def verify(side):
                check_trace(list(map(tuple, rows)), 1, 0x2c2a, (2, 1), turn, side)
            verify(True)
            with self.assertRaises(ValueError):
                verify(False)
            for bit in (1, 2, 4, 1 << 18):
                rows[250][3] ^= bit
                with self.assertRaises(ValueError):
                    verify(True)
                rows[250][3] ^= bit

    def test_untouched_restart_and_tap(self):
        rows = []
        for t in range(1640):
            on = int(t >= 806)
            rows.append([0x2c2a, t, EMPTY, 15 if t == 1402 else 6, 12,
                         2*on, on, on, 0x0c001e28, 4, 160, 0x2c2a,
                         2 if t else 0, on, 1400 if t >= 1400 else 0,
                         8 if t == 1400 else int(800 <= t < 805)])

        def verify():
            check_trace(list(map(tuple, rows)), 1, 0x2c2a, (2, 1))

        verify()
        for tick, field in ((0, 6), (1, 13), (55, 2), (805, 5), (806, 7),
                            (860, 11), (1400, 15)):
            with self.subTest(tick=tick):
                rows[tick][field] ^= 1
                with self.assertRaises(ValueError):
                    verify()
                rows[tick][field] ^= 1

    def test_duplicate_after_pickup(self):
        row = (0x2c2a, 0, 0x2c2a, 6, 12, 99, 999, 999, 0, 0, 0, 0, 999, 999, 0, 0)
        check_trace([row], 4, 0x2c2a, (2, 1))
        with self.assertRaises(ValueError):
            check_trace([row[:11]+(0x2c2a,)+row[12:]], 4, 0x2c2a, (2, 1))
