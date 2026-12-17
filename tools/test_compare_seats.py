import unittest

from compare_seats import FRAME, compare, sounds, trials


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

    def test_incomplete_or_mixed(self):
        for data in (b"", fixture(0)[:-1], fixture(0)[:-FRAME.size],
                     fixture(0, missing=True), fixture(3)):
            with self.assertRaises(ValueError):
                trials(data, 0)
        self.assertEqual(len(trials(fixture(0)*2, 0)), 2)
