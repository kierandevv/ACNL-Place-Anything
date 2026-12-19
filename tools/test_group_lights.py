import unittest

from check_group_lights import nearest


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
