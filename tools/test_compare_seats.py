import unittest

from compare_seats import DUAL_FRAME, FRAME, HEADER, check_seated_cues, compare, sounds, trials


def fixture(room, offset=0, travel=1, missing=False):
    rows = []
    for tick, action in enumerate([123, 124, 124, 125, 126]):
        frame = int(tick == 2)
        x = offset + frame*travel
        matrix = [1, 0, 0, x, 0, 1, 0, 0, 0, 0, 1, 0]
        rows.append(FRAME.pack(100*tick, room, 0x2C71, action, 174, frame, 0x100084C,
                               tick if action == 124 else 0, 1, frame,
                               *matrix, *([0]*84), *([offset]*15)))
    if missing:
        del rows[1]
    return b"".join(rows)


def overlap():
    rows = []
    slots = [(0, 0, 0, 0), (1, 11, 0, 0), (1, 11, 2, 12),
             (2, 12, 0, 0), (0, 0, 0, 0)]
    for row, (cue, handle, other, second) in zip(FRAME.iter_unpack(fixture(3)), slots):
        rows.append(DUAL_FRAME.pack(*row[:6], cue, handle, *row[8:], other, second))
    return HEADER.pack(b"SAT2", len(rows)) + b"".join(rows)


class SeatTiming(unittest.TestCase):
    def test_translation_and_motion(self):
        house = trials(fixture(3), 3)[0]
        town = trials(fixture(0, offset=32), 0)[0]
        self.assertEqual(compare(house, town), (0, 0, 0, 0))
        altered = trials(fixture(0, travel=2), 0)[0]
        self.assertEqual(compare(house, altered), (0, 0, 1, 0))

    def test_handle_replacement(self):
        events = sounds(trials(fixture(3), 3)[0])
        self.assertEqual([e[3] for e in events], [0, 1])
        self.assertAlmostEqual(events[0][4], 100 / 268123.48)

    def test_overlapping_handles_and_migration(self):
        data = overlap()
        runs = trials(data * 2, 3)
        self.assertEqual(len(runs), 2)
        events = sounds(runs[0])
        self.assertEqual([(e[0], e[3]) for e in events], [(1, 0), (2, 1)])
        for event in events:
            self.assertAlmostEqual(event[4], 200 / 268123.48)
        with self.assertRaises(ValueError):
            compare(runs[0], trials(fixture(0), 0)[0])

    def test_matching_omissions_fail_schedule(self):
        rows = []
        for frame in range(254):
            row = [0] * 123
            row[:8] = [frame, 3, 0x2E51, 124, 174, frame, 0, 0]
            if frame % 24 == 13:
                row[6:8] = [0x100090E, 1]
            rows.append(row)
        check_seated_cues(list(map(tuple, rows)))
        rows[61][7] = 0
        with self.assertRaises(ValueError):
            check_seated_cues(list(map(tuple, rows)))

    def test_invalid_block(self):
        data = overlap()
        for bad in (data[:5], data[:-1], data + data[:7], data + b"invalid!",
                    HEADER.pack(b"SAT2", 0), HEADER.pack(b"SAT2", 10) + data[8:] * 2):
            with self.assertRaises(ValueError):
                trials(bad, 3)

    def test_incomplete_or_mixed(self):
        for data in (b"", fixture(0)[:-1], fixture(0)[:-FRAME.size],
                     fixture(0, missing=True), fixture(3)):
            with self.assertRaises(ValueError):
                trials(data, 0)
        self.assertEqual(len(trials(fixture(0)*2, 0)), 2)
