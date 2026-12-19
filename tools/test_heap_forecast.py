import unittest

from check_heap_forecast import opening, replay


class ForecastTests(unittest.TestCase):
    def test_bridge_and_padding(self):
        state = (3292, 765952, 337, [(58724, 52444), (171128, 48648)])
        self.assertEqual(opening(state, (111184, 171128)), 157548)
        self.assertEqual(opening(state, (111180, 171128)), 0)
        self.assertEqual(opening(state, (300000, 300016)), 0)

    def test_replay_without_future_samples(self):
        rows = [[0]*64 for _ in range(72)]
        rows[69][6] = 1
        rows[70][62] = (1 << 31) | (1 << 16) | 53
        states = [(0, 120000, 0, [(152, 118000)])]*69
        states.extend([(0, 120000, 1, [(152, 60000), (70168, 47984)])]*2)
        self.assertEqual(list(replay(rows, states)), [(70, True)])
        rows[70][62] ^= 3 << 16
        with self.assertRaises(ValueError):
            list(replay(rows, states))

    def test_unknown_owner_and_overlapping_spans(self):
        rows = [[0]*64 for _ in range(72)]
        rows[69][6] = 1
        rows[70][62] = (1 << 31) | (1 << 16) | 53
        states = [(0, 120000, 0, [(152, 118000)])]*71
        self.assertEqual(list(replay(rows, states)), [(70, None)])
        rows[69][6] = 3
        with self.assertRaises(ValueError):
            list(replay(rows, states))
