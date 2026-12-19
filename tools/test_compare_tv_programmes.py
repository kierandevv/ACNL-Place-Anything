import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_tv_programmes import TRIAL, slide_trial, verify, walking_pair


def fixture():
    return [[0x2a5f, t, 0x7ffe if 138 <= t <= 760 else 0x2a5f, 11, 12,
             int(318 <= t < 686), int(316 <= t < 686), 0x1000a58, 0, 3,
             0, 0x3f000000, 0x3f800000, 0, 0x42000000, 0] for t in range(TRIAL)]


@unittest.skipIf(np is None, 'TV source checks require NumPy')
class Television(unittest.TestCase):
    def test_two_grips_and_landing(self):
        rows = fixture()
        actor = np.full(TRIAL, 304, dtype='<f4')
        actor[417:438] = np.linspace(304, 336, 22)[1:]
        actor[438:537] = 336
        actor[537:558] = np.linspace(336, 304, 22)[1:]
        for t, row in enumerate(rows):
            row[3] = 7
            row[7:9] = np.array([240, 367 if 439 <= t < 559 else 335],
                                dtype='<f4').view('<u4')
            row[10] = actor.view('<u4')[t]
            if 382 <= t < 462 or 502 <= t < 582:
                row[4] = 159
            for start, clip in ((409, 160), (529, 162)):
                if start <= t < start+31:
                    row[4] = clip + int(t >= start+6)
        slide_trial(rows, 0x2a5f, False, False)
        for tick, index in ((382, 4), (439, 8), (425, 10), (438, 10), (600, 10)):
            old = rows[tick][index]
            rows[tick][index] = 0
            with self.assertRaises(ValueError):
                slide_trial(rows, 0x2a5f, False, False)
            rows[tick][index] = old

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
