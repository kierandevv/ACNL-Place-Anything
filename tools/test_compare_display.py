import unittest

import compare_display as audit


def sample(length=460):
    rows = []
    for tick in range(length):
        present = 120 <= tick < 360 or (length == 440 and tick >= 120)
        held = int(272 <= tick < 277)
        clip = 159 if 274 <= tick < 280 else 12
        rows.append([0x29e0, tick, 0x7ffe if present else 0x29e0, 6, clip,
                     272, 335, 32768, 0, int(present), 272, 304, 2, 1, 0, held])
    return rows


class DisplayTests(unittest.TestCase):
    def test_timing_and_pickup(self):
        key, values = next(audit.trial(sample()))
        self.assertEqual(key, ('29E0', 'front'))
        self.assertEqual(values, ('12@1 159@3 12@9', '', '', 'returned'))
        self.assertEqual(next(audit.trial(sample(440)))[1][-1], 'not sampled')

    def test_missing_update(self):
        raw = b''.join(audit.ROW.pack(*r) for r in sample() if r[1] != 278)
        with self.assertRaises(ValueError):
            list(audit.blocks(raw))
        with self.assertRaises(ValueError):
            list(audit.blocks(raw[:-1]))

    def test_invalid_pair(self):
        for tick, column, value in [(0, 9, 1), (272, 2, 0x29e0), (272, 9, 0),
                                    (273, 9, 2), (275, 15, 0), (459, 2, 0x7ffe)]:
            rows = sample()
            rows[tick][column] = value
            with self.assertRaises(ValueError):
                list(audit.trial(rows))

    def test_incomplete_report(self):
        with self.assertRaises(ValueError):
            audit.report({}, {}, None)
