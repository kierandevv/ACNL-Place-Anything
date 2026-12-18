import io
import unittest

import compare_receivers as audit


def window():
    rows = [[0]*16 for _ in range(378)]
    for start in (1, 191):
        for row in rows[start:start+5]:
            row[5] = 123
    return rows


class TwoTapTests(unittest.TestCase):
    def compare(self, first, second, kind):
        return audit.report({1: first}, {1: second}, {1: kind}, io.StringIO())

    def test_voice_offset(self):
        a, b = window(), window()
        for row in b:
            row[6] = 1
        self.assertEqual(audit.activity(b, 45), 10)
        self.assertEqual(self.compare(a, b, 45), 0)
        for row in b:
            row[5] = 0
        with self.assertRaises(ValueError):
            self.compare(a, b, 45)

    def test_replayed_or_late_note(self):
        for tick in (0, 15, 370):
            b = window()
            b[tick][5] = 1
            with self.assertRaises(ValueError):
                self.compare(window(), b, 45)
        b = window()
        b[191][5] = 0
        with self.assertRaises(ValueError):
            self.compare(window(), b, 45)

    def test_both_switches_must_complete(self):
        for kind in audit.SWITCHES:
            a, b = window(), window()
            with self.assertRaises(ValueError):
                self.compare(a, b, kind)
            for rows in (a, b):
                for row in rows[6:196]:
                    row[13] = 1
            self.assertEqual(self.compare(a, b, kind), 0)
            b[6][13] = 0
            self.assertEqual(self.compare(a, b, kind), 1)

    def test_short_sound(self):
        a, b = window(), window()
        for row in a[:93]:
            row[5] = 1
        self.assertEqual(self.compare(a, b, 59), 1)

    def test_long_trigger(self):
        a, b = window(), window()
        with self.assertRaises(ValueError):
            self.compare(a, b, 3)
        for rows in (a, b):
            for row in rows[6:307]:
                row[13] = 1
        self.assertEqual(self.compare(a, b, 3), 0)
        b[306][13] = 0
        self.assertEqual(self.compare(a, b, 4), 1)

    def test_missing_set(self):
        with self.assertRaises(ValueError):
            audit.report({}, {}, {1: 45}, io.StringIO())
