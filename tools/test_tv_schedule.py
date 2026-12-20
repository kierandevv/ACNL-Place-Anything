import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from check_tv_schedule import check_pair


def trace():
    data = [[0]*43 for _ in range(200)]
    for p in (14, 19, 2):
        for i in range(600):
            r = [0]*43
            r[10:13] = [i, (p << 8) | 12, p]
            r[19:22] = np.array([.45, 1, .45 if i or p == 14 else 0], '<f4').view('<u4')
            r[38:40] = [0x6000012+p, 12]
            r[42] = p if i or p == 14 else data[-1][42]
            data.append(r)
    return data


@unittest.skipIf(np is None, 'TV comparison requires NumPy')
class Schedule(unittest.TestCase):
    def test_transition(self):
        room, town = trace(), trace()
        expected = (14, 19, 2)
        check_pair(room, town, expected, True)
        # A stale sound bank, stalled picture, extra mute or dropped frame must fail.
        for t, field in [(800, 38), (801, 42), (801, 21), (999, 10), (1000, 40), (1400, 12)]:
            with self.subTest(t=t, field=field):
                old = town[t][field]
                town[t][field] = room[t-1][field] if field != 40 else 256
                with self.assertRaises(ValueError):
                    check_pair(room, town, expected, True)
                town[t][field] = old
