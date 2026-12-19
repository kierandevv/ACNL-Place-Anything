import unittest

from check_slot_wait import (Queue, check_delay, check_tight_pool, checked_request, close_windows,
                             first_retry_difference, gap_phase, percentile, pressure_streaks)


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

    def test_clearance_after_successful_pool_check(self):
        old = [0]*16
        old[8] = 1
        row = [0]*16
        row[1], row[2], row[10], row[13] = 1492, 914.88, 1 << 30, 256
        records = [(0x2d42, 46, 29)]
        self.assertEqual(checked_request(old, row, records), 0)
        for index, value in [(2, 913), (3, 1), (8, 1), (13, 0), (13, 512), (10, (1 << 30) | 53)]:
            bad = row.copy()
            bad[index] = value
            self.assertEqual(checked_request(old, bad, records), bad[10])

    def test_close_windows(self):
        records = {37: (0x2d42, 48, 27)}
        def row(x, drawn=0):
            return [0, x*32, 28*32, 0, 0, 0, drawn << 5]

        rows = [row(45), row(45), row(45, 1), row(46), row(44), row(45), row(46)]
        self.assertEqual(list(close_windows(rows, records, range(1, 7))),
                         [(37, 1, 2), (37, 3, 4), (37, 5, 7)])

    def test_retry_comparison(self):
        refused = (1 << 30) | (33 << 8) | 53
        def row(ev):
            return [0]*10 + [ev, 0, 0, 0]

        old = [row(refused), row(0), row(refused), row(refused)]
        changed = old[:3] + [row(refused | (1 << 31) | (30 << 16))]
        self.assertEqual(first_retry_difference(old, changed), (3, 33, 29))
        with self.assertRaisesRegex(ValueError, 'Drift'):
            first_retry_difference(old[1:], changed[1:])
        changed[-1] = row(refused)
        changed[-1][12] = 42
        self.assertIsNone(first_retry_difference(old, changed))

    def test_visitor_wait_after_pool_check(self):
        old, row = [0]*16, [0]*16
        old[9] = 1 << 15
        row[10], row[13] = (1 << 30) | (47 << 8), 1
        records = [(0x2d42, 50, 29)]*48
        self.assertEqual(checked_request(old, row, records), 0)
        for index, value in [(4, 1), (9, 2), (13, 0), (13, 2), (10, row[10] | 8)]:
            bad = row.copy()
            bad[index] = value
            self.assertEqual(checked_request(old, bad, records), bad[10])

    def test_small_stage_fallback(self):
        def row(flags=0, stage=367776):
            return (0,)*12 + (stage, flags, 0, 0)

        prefix = [row()]*3 + [row(1 << 16)]
        flags = (216 << 22) | (1 << 20) | (1 << 16)
        active = row(flags, 131072)
        self.assertEqual(check_tight_pool(prefix + [active], 216)[-1][13], 0)
        for bad in (row(flags, 131071), row(flags | (1 << 17)), row(flags | (1 << 18)),
                    row(1 << 16), row(flags ^ (1 << 22))):
            with self.assertRaises(ValueError):
                check_tight_pool(prefix + [active, bad], 216)

    def test_model_pressure_runs(self):
        def row(mask, old=0, status=53):
            event = (3 << 30) | (old << 16) | status if old else 0
            return [0]*3 + [mask & 0xffffffff, mask >> 32] + [0]*5 + [event]

        rows = [row((1 << 47) | 7), row(7, 48), row(6, 1), row(4, 2, 8), row(0, 3)]
        self.assertEqual(list(pressure_streaks(rows, range(1, 5))), [2, 1])
        self.assertEqual(list(pressure_streaks(rows, range(2, 4))), [1])
        for invalid in [row(1, 48), row(7, 2), row(7, 49), row(15, 48)]:
            with self.assertRaisesRegex(ValueError, 'pressure'):
                list(pressure_streaks([rows[0], invalid], range(1, 2)))

    def test_nearest_rank(self):
        self.assertEqual(percentile(range(1, 21), 95), 19)

    def test_reuse_is_not_a_new_matrix(self):
        q = Queue()
        q.update(0, 1, 1, 0, 1 << 30)
        q.update(1, 3, 1, 1, 0)
        request = (7 << 28) | (1 << 16) | (1 << 8) | 53
        pieces = {0: (0x2d42, 39, 29, 0, 0, 0), 1: (0x2d42, 48, 29, 0, 0, 0)}
        q.update(2, 3, 2, 2, request, pieces)
        self.assertEqual(q.frames, [1])
        self.assertEqual(q.transfers, [(2, 0, 1)])
        with self.assertRaisesRegex(ValueError, 'transfer'):
            q.update(3, 3, 1, 1, request & ~(1 << 8), pieces)

    def test_retry_age(self):
        refusal = [0]*10 + [(1 << 30) | 53]
        moved = [0]*10 + [(7 << 28) | (2 << 16) | 53]
        idle = [0]*11
        check_delay([refusal] + [idle]*299 + [moved])
        with self.assertRaisesRegex(ValueError, 'Premature'):
            check_delay([refusal] + [idle]*298 + [moved])
        with self.assertRaisesRegex(ValueError, 'Premature'):
            check_delay([refusal] + [idle]*299 + [[0]*10 + [1 << 30], moved])
