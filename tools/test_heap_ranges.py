import unittest

from check_heap_ranges import difference, dips, releases


class RangeTests(unittest.TestCase):
    def test_merged_holes(self):
        new = [(58724, 269232)]
        old = [(58724, 111184), (171128, 219792), (221412, 269232)]
        self.assertEqual(list(difference(new, old)), [(111184, 171128), (219792, 221412)])
        self.assertEqual(list(difference(old, new)), [])

    def test_isolated_retirement(self):
        rows = [[0]*64 for _ in range(72)]
        states = [(0, 1024, 4, [(152, 100)])]*71 + [(0, 1024, 2, [(152, 180)])]
        rows[69][6] = 1
        rows[70][62] = (1 << 31) | (1 << 16)
        self.assertEqual(list(releases(rows, states)), [(70, 0, 1, 80, 2)])
        rows[71][6] = 2
        self.assertEqual(list(releases(rows, states)), [])
        rows[71][6] = 0
        states[-1] = states[-2]
        with self.assertRaises(ValueError):
            list(releases(rows, states))

    def test_first_recovery_in_dip(self):
        rows = [[0]*64 for _ in range(3541)]
        for r in rows:
            r[9] = 4095
        rows[1270][6] = 1 << 11
        rows[1271][9] = 127
        rows[1272][61] = 97000
        states = [(0, 1024, 10, [(152, 40), (256, 40)])]*3541
        states[1272] = (0, 1024, 8, [(152, 400)])
        self.assertEqual(list(dips(rows, states, {11: (0x309c,)})),
                         [(1271, 1271, 1271, 7, 1272, 0x309c, 2)])
        rows[1272][61] = 95000
        self.assertEqual(list(dips(rows, states, {})),
                         [(1271, 1271, 1271, 7, None, None, None)])
