import unittest

from seat_cues import starts, transitions


def sample(frame, handle, action=124, item="2C71"):
    row = [item, 0, 0, action, 174, frame] + [0] * 14
    return " ".join(map(str, row + ["100084C", handle] + [0] * 13))


class SeatCues(unittest.TestCase):
    def test_handle_lifetime(self):
        lines = [sample(3, "AB"), sample(4, "CD"), sample(4, 0, item="2F8D"),
                 sample(5, 0), sample(6, 0, action=6), sample(3, "FF")]
        self.assertEqual(list(transitions(lines, 0x2C71)), [
            (1, 124, 174, 3, "0100084C", 1),
            (1, 124, 174, 5, "0100084C", 0),
            (2, 124, 174, 3, "0100084C", 1)])

    def test_clip_boundary_and_repeat(self):
        rows = [sample(3, "AB"), sample(0, "AB", action=125), sample(1, 0, action=126),
                sample(2, "AC", action=126), sample(6, 0, action=6), sample(3, "FF")]
        events = list(transitions(rows, 0x2C71))
        self.assertEqual(starts(events, 1), [
            (124, 174, 3, "0100084C"), (126, 174, 2, "0100084C")])
        self.assertEqual(starts(events, 2), [(124, 174, 3, "0100084C")])

    def test_missing_audio_fields(self):
        with self.assertRaises(ValueError):
            list(transitions(["2C71 0 0 124 174 3"], 0x2C71))
