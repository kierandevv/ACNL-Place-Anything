import unittest

from check_group_lights import check_start, nearest


class NearestLight(unittest.TestCase):
    def test_ties_allow_either_source(self):
        lit = [(39, 25), (42, 25), (45, 25)]
        player = (1312, 816)
        self.assertTrue(nearest(lit, player, (1264, 136, 816)))
        self.assertTrue(nearest(lit, player, (1360, 136, 816)))
        self.assertFalse(nearest(lit, player, (1456, 136, 816)))
        self.assertFalse(nearest(lit, player, (1360, 112, 816)))

    def test_limit(self):
        self.assertFalse(nearest([], (1264, 816), (1264, 136, 816)))
        self.assertFalse(nearest([(39, 25)], (1520, 816), (1264, 136, 816)))
        self.assertTrue(nearest([(39, 25)], (1519, 816), (1264, 136, 816)))


class InitialLight(unittest.TestCase):
    def test_mounted_light_off_before_first_update(self):
        records = {0: (0x2fe3, 40, 29, 0, 0, 0), 3: (0x2a0a, 40, 29, 0, 1, 0)}
        empty = (0,)*35
        settled = empty + (0x2a0a, 0, 0, 1, 0)
        rows = [empty + (0,)*5, empty + (0x2a0a, 0, 1, 1, 120)] + [settled]*248
        self.assertEqual(check_start(rows, records, 9, True), 1)
        with self.assertRaisesRegex(ValueError, 'First light flag'):
            check_start(rows, records, 9, False)
        rows[1] = empty + (0x2a0a, 0, 0, 1, 120)
        self.assertEqual(check_start(rows, records, 9, False), 0)
        rows[249] = empty + (0x2a0a, 1, 1, 1, 0)
        with self.assertRaisesRegex(ValueError, 'Light state'):
            check_start(rows, records, 9, False)
