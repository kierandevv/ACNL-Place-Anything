import io
import struct
import unittest
from unittest.mock import patch

import compare_reach as audit
import compare_distance as grid


def bits(value):
    return struct.unpack('<I', struct.pack('<f', value))[0]


def trial():
    rows = [[0x2000, tick, 0x7ffe] + [0]*13 for tick in range(2060)]
    rows[0][2] = rows[-1][2] = 0x2000
    for side, (x, z) in enumerate(((6, 31), (6, -31), (-31, 6), (31, 6))):
        first = 272 + side*420
        for t, row in enumerate(rows[first:first+378]):
            row[4:8] = [159, audit.ANGLES[side], 240, 368]
            row[9:13] = [123, bits(240+x), bits(368+z), 2]
            row[13] = int(not side and 6 <= t < 196)
            row[15] = int(t < 5 or 190 <= t < 195)
    return rows


class ApproachTests(unittest.TestCase):
    def test_distance_outcomes(self):
        rows = trial()[272:412]
        self.assertEqual(grid.outcome(rows), 'use')
        for row in rows:
            row[13] = 0
        self.assertEqual(grid.outcome(rows), 'reach')
        for row in rows:
            row[4] = 12
        self.assertEqual(grid.outcome(rows), 'idle')
        house = {(6, 31): rows}
        town = {(6, 31): [row[:] for row in rows]}
        self.assertEqual(grid.report(house, town, io.StringIO()), 0)
        town[6, 31][7][4] = 159
        self.assertEqual(grid.report(house, town, io.StringIO()), 1)

    def test_incomplete(self):
        for tick, field, value in ((272, 10, bits(241)), (272, 5, 0), (300, 9, 456),
                                   (274, 4, 12), (462, 15, 0), (2059, 2, 0x7ffe)):
            rows = trial()
            rows[tick][field] = value
            with self.assertRaises(ValueError):
                audit.capture(rows, 6)

    @patch('compare_reach.catalog.audit', return_value=[])
    @patch('compare_reach.catalog.checklist')
    def test_comparison(self, checklist, _):
        def compare():
            return audit.report({0x2000: house}, {0x2000: town}, b'',
                                bytes([0, 0, 0, 0, 8]*2), io.StringIO(), True)
        house, town = audit.capture(trial(), 6), audit.capture(trial(), 6)
        checklist.return_value = [('2000', 'candidate', '', 41, 0)]
        self.assertEqual(compare(), 0)
        for column, value in ((4, 12), (5, 1024), (10, bits(241)), (13, 1)):
            original = town[1][7][column]
            town[1][7][column] = value
            self.assertEqual(compare(), 1)
            town[1][7][column] = original
        checklist.return_value.append(('2001', 'candidate', '', 45, 0))
        with self.assertRaises(ValueError):
            compare()

    @patch('compare_reach.catalog.audit', return_value=[])
    @patch('compare_reach.catalog.checklist', return_value=[('2000', 'candidate', '', 45, 0)])
    def test_note_sides(self, *_):
        windows = audit.capture(trial(), 6)
        for tick in (1, 191):
            windows[0][tick][14] = 1
        scenes = {0x2000: windows}
        def compare():
            return audit.report(scenes, scenes, b'', bytes([0, 0, 0, 0, 8]), io.StringIO())
        self.assertEqual(compare(), 0)
        windows[2][1][14] = 1
        with self.assertRaises(ValueError):
            compare()
