import unittest

from check_table_poses import ITEMS, METRONOME, beats, check_ending, indoor_cues, layout, transition


class TablePoses(unittest.TestCase):
    def test_coast_follows_beat_phase(self):
        for ready, tap, coast in ((8, 1206, 1208), (12, 546, 572)):
            kind, states, cue = transition(METRONOME, 2, ready, tap, {}, {})
            self.assertEqual(kind, 48)
            self.assertIsNone(cue)
            self.assertEqual(states, [(ready, 4), (tap, 0), (coast, 1), (coast+21, 2)])
        self.assertEqual(beats(8, 89), [(8, 0x1000866), (28, 0x1000865),
                                        (48, 0x1000865), (68, 0x1000865), (88, 0x1000866)])

    def test_repeat_cue_both_directions(self):
        cues = indoor_cues()
        for end in (1, 3):
            self.assertEqual(cues[0x2e88, end], 0x10008f5)

    def test_independent_saved_states(self):
        states = set()
        for n in range(8):
            self.assertEqual(layout(n, 0), layout(n, 2))
            self.assertEqual(set(layout(n, 3)), set(range(4)))
            for step in (0, 1):
                for j, r in layout(n, step).items():
                    if j >= 4:
                        states.add((r[0], r[4]))
        self.assertEqual(states, {(item, power) for item in set(ITEMS) for power in (1, 2)})

    def test_only_allow_single_release_difference(self):
        a = [(0,)]*6 + [(42,)]*3 + [(0,)]*3
        b = [(0,)]*6 + [(42,)]*4 + [(0,)]*2
        check_ending(a, b, [9])
        for diffs in ([6], [8, 9], [11]):
            with self.assertRaises(ValueError):
                check_ending(a, b, diffs)
        b[9] = (43,)
        with self.assertRaises(ValueError):
            check_ending(a, b, [9])
