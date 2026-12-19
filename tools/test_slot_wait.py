import unittest

from check_slot_wait import Queue, gap_phase, percentile


class SlotWait(unittest.TestCase):
    def test_two_stages_and_first_matrix(self):
        q = Queue()
        bit = 1 << 37
        selected = (1 << 30) | (37 << 8)
        q.update(1260, bit, 0, 0, 0)
        self.assertEqual(gap_phase(q, 37), 'unselected')
        q.update(1261, bit, 0, 0, selected | 8)
        self.assertEqual(gap_phase(q, 37), 'requested')
        q.update(1262, bit, 0, 0, selected | 53)
        q.update(1263, bit, bit, 0, selected)
        self.assertEqual(gap_phase(q, 37), 'matrix')
        q.update(1264, bit, bit, bit, 0)
        self.assertEqual(q.closed, [(1263, 37, 1, 2)])
        self.assertEqual(q.frames, [1])
        self.assertEqual(q.refused, {8: 1, 53: 1})

    def test_leaving_range_resets_request(self):
        q = Queue()
        q.update(0, 1, 0, 0, (1 << 30) | 53)
        q.update(1, 0, 0, 0, 0)
        self.assertEqual(gap_phase(q, 0), 'outside')
        q.update(2, 1, 1, 0, 1 << 30)
        self.assertEqual(q.cancelled, [(1, 0, 1)])
        self.assertEqual(q.closed, [(2, 0, 0, 0)])

    def test_reject_inconsistent_trace(self):
        for args in [(1, 1, 0, 0), (1, 0, 1, 0), (0, 0, 0, 1 << 30),
                     (1, 1, 0, (1 << 30) | 8), (1, 0, 0, 1 << 30)]:
            with self.assertRaises(ValueError):
                Queue().update(0, *args)

    def test_nearest_rank(self):
        self.assertEqual(percentile(range(1, 21), 95), 19)
