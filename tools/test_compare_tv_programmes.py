import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_tv_programmes import TRIAL, verify, walking_pair


def fixture():
    return [[0x2a5f, t, 0x7ffe if 138 <= t <= 760 else 0x2a5f, 11, 12,
             int(318 <= t < 686), int(316 <= t < 686), 0x1000a58, 0, 3,
             0, 0x3f000000, 0x3f800000, 0, 0x42000000, 0] for t in range(TRIAL)]


@unittest.skipIf(np is None, 'TV source checks require NumPy')
class Television(unittest.TestCase):
    def test_source_and_coordinates(self):
        rows = fixture()
        self.assertEqual(list(verify(rows, 0x2a5f, 11)[0]), [.5, 1, 0, 32])
        rows[365][7:9] = [0x43800000, 0x43900000]
        self.assertEqual(list(walking_pair(rows, 0x2a5f, 11)[0]), [256, 288, .5, 1, 0, 32])
        with self.assertRaisesRegex(ValueError, 'unexpected cues'):
            verify(rows, 0x2a5f, 11)
        rows[405][7] = 0x7fc00000
        with self.assertRaisesRegex(ValueError, 'non-finite position'):
            walking_pair(rows, 0x2a5f, 11)

    def test_single_update_regressions(self):
        for tick, column, bad in [(138, 2, 0x2a5f), (761, 2, 0x7ffe), (316, 6, 0),
                                  (318, 5, 0), (686, 5, 1), (365, 3, 9), (679, 9, 0),
                                  (441, 12, 0x7f800000), (420, 14, 0x7fc00000)]:
            with self.subTest(tick=tick, column=column):
                rows = fixture()
                rows[tick][column] = bad
                with self.assertRaises(ValueError):
                    verify(rows, 0x2a5f, 11)


if __name__ == '__main__':
    unittest.main()
