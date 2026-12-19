import unittest

from compare_motor_stream import SIZE, check


def fixture(initial):
    item, vt = 0x2c2a, 0xc99e08
    rows = [[0]*16 for _ in range(SIZE)]
    rows[260][2] = item
    for t in range(260, SIZE):
        rows[t][0] = item
    for begin, end, tap in ((398, 700, None), (1104, 1650, 1450),
                            (2054, 2600, 2400), (3004, 3750, 3400)):
        for t in range(begin, end):
            r = rows[t]
            on = initial ^ int(tap is not None and t >= tap+6)
            r[2] = 0x7ffe
            r[3] = 2 if initial and tap and tap+6 <= t < tap+16 else on
            r[5:8] = on, on, vt
            r[9], r[11], r[12], r[13] = 1, 0xc7984c, 2, 2
            r[15] = int(tap is not None and tap <= t < tap+5)
        if tap:
            initial ^= 1
    rows[3752][4], rows[3762][2], rows[-1][2] = 166, item, 0x29e5
    return rows


class MotorStream(unittest.TestCase):
    def test_first_frame_and_coast(self):
        for initial in (0, 1):
            rows = fixture(initial)
            check(list(map(tuple, rows)), 0x2c2a, initial)
            for tick, field in ((900, 9), (1104, 5), (1105, 3), (1456, 3),
                                (1465, 3), (1466, 3), (2054, 6), (3004, 13),
                                (3406, 2), (3762, 2)):
                with self.subTest(initial=initial, tick=tick):
                    rows[tick][field] ^= 1 if field != 13 else 2
                    with self.assertRaises(ValueError):
                        check(list(map(tuple, rows)), 0x2c2a, initial)
                    rows[tick][field] ^= 1 if field != 13 else 2
