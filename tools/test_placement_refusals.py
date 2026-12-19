import unittest

from compare_placement_refusals import BLOCKED, PERSON, SENT, TABLE, check, decision, replay


def refusal():
    point = (1296*8 << 16) | (936*8)
    return [0, 239, TABLE, PERSON, 2, 0, 0, 0, (40 << 16) | 29, 2, point, 0,
            (39 << 16) | 29, 2, point, 0]


class PlacementRefusals(unittest.TestCase):
    def test_both_footprints(self):
        row = refusal()
        self.assertEqual(decision(row, 2060, 'A', 9), 'person')
        row[3] = BLOCKED
        self.assertEqual(decision(row, 2059, 'A', 9), 'person')
        with self.assertRaises(ValueError):
            decision(row, 2060, 'A', 9)
        row[3], row[13], row[14] = SENT, 4, 0
        self.assertEqual(decision(row, 2060, 'A', 9), 'alternate')

    def test_rejects_stale_position_or_transfer(self):
        for field, value in ((2, 0x7ffe), (5, 1), (10, 0), (14, 0), (12, 0)):
            with self.subTest(field=field):
                rows = [refusal() for _ in range(400)]
                check(rows, 2060, 'A', 9)
                rows[239][field] = value
                with self.assertRaises(ValueError):
                    check(rows, 2060, 'A', 9)

    def test_refused_support_stops_replay(self):
        rows = [refusal() for _ in range(940)]
        for row in rows:
            row[5:7] = 999, 999
        self.assertEqual(replay(list(map(tuple, rows)), 'A', 0, 0x2a95), 'person')
        for t, field, value in ((260, 2, 0x2a95), (380, 0, 1), (398, 6, 0)):
            with self.subTest(t=t):
                before = rows[t][field]
                rows[t][field] = value
                with self.assertRaises(ValueError):
                    replay(list(map(tuple, rows)), 'A', 0, 0x2a95)
                rows[t][field] = before
