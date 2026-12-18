import unittest

from catalog import STEREO_CYCLES
from compare_music_players import compare


class MusicPlayerTests(unittest.TestCase):
    def setUp(self):
        self.items = STEREO_CYCLES[0][:1]
        item, = self.items
        self.rows = []
        for t in range(680):
            state = 0 if t < 280 or t >= 540 else 1 if t < 296 else 7
            slot = item if t < 138 or t >= 561 else 0x7ffe
            self.rows.append((item, t, slot, 0, 0, state, 2, int(state == 7), 3) + (0,)*7)

    def test_protocol(self):
        compare(self.rows, self.rows.copy(), self.items)
        for t, column in [(138, 2), (561, 2), (296, 5), (510, 7), (520, 14), (540, 7)]:
            with self.subTest(t=t, column=column):
                changed = [list(row) for row in self.rows]
                changed[t][column] ^= 1
                with self.assertRaises(ValueError):
                    compare(list(map(tuple, changed)), self.rows, self.items)

    def test_unique_models(self):
        items = [item for cycle in STEREO_CYCLES for item in cycle]
        self.assertEqual(len(items), 24)
        self.assertEqual(len(set(items + [0x2a5e, 0x2c46])), 26)
