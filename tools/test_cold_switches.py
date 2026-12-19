import unittest

from check_cold_switches import check_play, expected_clip, layout, references


class ColdSwitches(unittest.TestCase):
    def test_each_item_starts_both_on_and_off(self):
        states = set()
        for col in range(16):
            for cycle in (0, 1):
                for item, _, _, _, power, _ in layout(col, cycle).values():
                    states.add((item, power))
        self.assertEqual(states, {(item, power) for item in references() for power in (1, 2)})

    def test_first_poll_matters_even_if_next_poll_is_correct(self):
        records = {0: (0x302e, 39, 25, 0, 1, 0)}
        first = (0,)*8 + (0x302e, 0, 1, 1, 120)
        settled = (0,)*8 + (0x302e, 0, 0, 1, 0)
        refs = references()
        self.assertEqual(check_play([first, settled], records, refs, True), 1)
        with self.assertRaisesRegex(ValueError, '302E at 0'):
            check_play([first, settled], records, refs, False)
        fixed = (0,)*8 + (0x302e, 0, 0, 1, 120)
        self.assertEqual(check_play([fixed, settled], records, refs, False), 0)

    def test_hand_warming_boundaries(self):
        ages = [1, 2, 6, 7, 8, 71, 72, 103, 104]
        for item in (0x2b36, 0x2c19, 0x2c1a):
            self.assertEqual([expected_clip(item, age) for age in ages],
                             [12, 159, 159, 608, 608, 608, 609, 609, 12])
        self.assertEqual([expected_clip(0x2b35, age) for age in ages],
                         [12, 159, 159, 159, 12, 12, 12, 12, 12])
