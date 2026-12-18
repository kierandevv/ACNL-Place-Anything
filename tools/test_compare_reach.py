import io
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import compare_reach as audit
import compare_distance as grid
import compare_drag as drag
import compare_pickup as pickup
import compare_table_pickup as table
import compare_walkup as walk
import compare_wide as wide
import replay_reach as replay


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
    def test_far_pickup_window(self):
        rows = [[0]*16 for _ in range(100)]
        for t, r in enumerate(rows):
            r[2] = 0x7ffe if t < 4 else 0x2ba3
            r[4] = 167 if 2 <= t < 32 else 12
            r[13] = 101 if t < 11 else 0
            r[14] = bits(max(0, min(1, (10-t)/7)))
            r[15] = 2048 if t < 4 else 0
        def check():
            table.check(rows, 0, 0x2ba3, 167, 13, True)
        check()
        for t, k, bad in ((2, 4, 166), (4, 2, 0x7ffe), (4, 14, bits(1)), (11, 13, 101)):
            old = rows[t][k]
            rows[t][k] = bad
            with self.assertRaises(ValueError):
                check()
            rows[t][k] = old

    def test_pickup_window(self):
        rows = [[0x2a6c, t, 0x7ffe, 6, 12, 32768, bits(240), bits(368), 0, 123,
                 bits(272), bits(399), 2, 0, 0, 2048 if 272 <= t < 276 else 0]
                for t in range(500)]
        rows[0][2] = rows[-1][2] = 0x2a6c
        rows[-1][9] = 0
        def check():
            return pickup.capture(rows, (32, 31, 32768), 1)
        self.assertEqual(check(), (False, 32, 31))
        for t in range(273, 500):
            r = rows[t]
            r[2] = 0x2a6c
            r[4] = 37 if 274 <= t < 300 else 12
            r[12] = 6 if t < 280 else 0
            if t >= 280:
                r[9] = 0
        self.assertEqual(check(), (True, 32, 31))
        for t, k, bad in ((272, 10, bits(276)), (273, 2, 0x7ffe), (277, 4, 12),
                          (279, 12, 0), (290, 9, 123), (499, 2, 0x7ffe)):
            old = rows[t][k]
            rows[t][k] = bad
            with self.assertRaises(ValueError):
                check()
            rows[t][k] = old

    def test_quarter_turn(self):
        self.assertEqual(drag.quarter_turn(3, 'west', 1),
                         (47, 26, 49152, (0x40000000, 164, 3, 32768)))
        self.assertEqual(drag.quarter_turn(4, 'east', 3),
                         (63, -42, 49152, (0x80000000, 165, 3, 0)))
        with self.assertRaises(ValueError):
            drag.quarter_turn(1, 'west', 1)

    def test_held_turn_pivot(self):
        item = 0x2f48
        rows = [[item, t, 0x7ffe] + [0]*13 for t in range(1340)]
        rows[0][2] = rows[-1][2] = item
        for t in range(272, 1219):
            r = rows[t]
            turn, dt = divmod(t-272, 240)
            r[4:8] = [164 if 27 <= dt < 51 else 159, 32768, bits(256 if t < 562 else 224), bits(352)]
            if t < 274 or t >= 1068:
                r[4] = 12
            r[9:13] = [123, bits(230), bits(399), 3 if 26 <= dt < 41 else 2]
            r[14] = ((turn + (dt >= 41)) % 4)*16384
            r[15] = int(t < 1066) | (0x10000000 if 25 <= dt < 34 else 0)
        def capture():
            return drag.capture_rows([rows], 'west', {item: 3}, continuous=True)
        self.assertEqual(len(capture()[item][0]), 947)
        for t, k, bad in ((562, 6, bits(256)), (620, 15, 0), (779, 4, 159), (1100, 8, 518)):
            old = rows[t][k]
            rows[t][k] = bad
            with self.assertRaises(ValueError):
                capture()
            rows[t][k] = old

    def test_large_movements(self):
        item = 0x3030
        for shape, offset, depth in ((3, 26, 47), (4, 42, 63)):
            rows = [[item, t, 0x7ffe] + [0]*13 for t in range(1340)]
            rows[0][2] = rows[-1][2] = item
            for move, (stick, clip, phase, yaw) in enumerate(drag.MOVES):
                first = 272 + move*240
                for t, row in enumerate(rows[first:first+215]):
                    row[3:6] = [6, clip if t == 27 else 12, 32768]
                    row[6:8] = [bits(240), bits(304 if move == 0 and t == 214 else 336)]
                    row[9:13] = [123, bits(240+offset), bits(336+depth-32*(move == 1)),
                                 phase if t == 32 else 2]
                    row[14] = yaw
                    row[15] = int(t < 74 or (move >= 2 and 100 <= t < 105))
                    if 25 <= t < 34:
                        row[15] |= stick
            def capture():
                return drag.capture_rows([rows], 'east', {item: shape})
            self.assertEqual(len(capture()[item]), 4)
            for tick, column, bad in ((348, 3, 42), (272, 10, bits(250)), (966, 14, 0)):
                original = rows[tick][column]
                rows[tick][column] = bad
                with self.assertRaises(ValueError):
                    capture()
                rows[tick][column] = original

    def test_wide_contacts(self):
        self.assertEqual(wide.contact(1, 0), (-10, 31))
        self.assertEqual(wide.contact(1, 23), (47, -15))
        self.assertEqual(wide.contact(2, 24), (30, 47))
        self.assertEqual(wide.contact(3, 26), (-63, 30))
        self.assertEqual(wide.contact(4, 21), (-46, -63))
        # Pivot swap does not change the measured player coordinate.
        r = trial()[272]
        r[6] = 272
        self.assertEqual(wide.relative(r, (256, 368)), (-10, 31))

    def test_wide_busy_and_repeat(self):
        item = 0x303c
        rows = [[item, tick, 0x7ffe] + [0]*13 for tick in range(5980)]
        rows[0][2] = rows[-1][2] = item
        for test in range(28):
            start = 272+200*test
            x, z = wide.contact(4, test)
            for t, row in enumerate(rows[start:start+155]):
                row[3:8] = [6, 159 if t else 12, audit.ANGLES[test % 4], 240, 336]
                row[9:13] = [123, bits(240+x), bits(336+z), 2]
                row[15] = int(t < 5)
        origin = (240, 368)
        kinds = {item: (9, 4)}
        good = wide.capture(rows, 4, origin)
        rows[272][3:5] = [42, 28]
        with self.assertRaisesRegex(ValueError, 'busy'):
            wide.capture(rows, 4, origin)
        with patch.object(Path, 'read_bytes', return_value=b''), patch('compare_wide.blocks', return_value=[rows]):
            with self.assertRaisesRegex(ValueError, 'Missing repeat'):
                wide.samples([Path("unused")], kinds, origin, [item])
            with patch('compare_wide.capture', return_value=good) as capture:
                paths = [Path("unused"), Path("unused")]
                self.assertEqual(wide.samples(paths, kinds, origin, [item]), {item: good})
                capture.assert_called_once()
                with self.assertRaisesRegex(ValueError, 'Duplicate'):
                    wide.samples(paths, kinds, origin)

    def test_walkup_requires_the_actual_route(self):
        rows = [[0]*16 for _ in range(480)]
        for i, row in enumerate(rows[260:]):
            row[2] = 0x7ffe
            row[4:8] = [13 if 14 <= i < 42 else 12, 32768, 240, 336]
            row[9:13] = [123, bits(240), bits(382), 2]
            row[15] = walk.STICK[0] if 12 <= i < 42 else int(60 <= i < 65)
        self.assertEqual(len(walk.window(rows, 0, 0)), 208)
        for field, bad in ((15, 0), (10, bits(241)), (5, 0), (9, 999)):
            before = rows[272][field]
            rows[272][field] = bad
            with self.assertRaises(ValueError):
                walk.window(rows, 0, 0)
            rows[272][field] = before

    def test_axis_replay(self):
        # No archive is required on an axis. Validate a known straight
        # approach and verify the replay catches a single displaced step.
        rows = trial()[272:283]
        for i, row in enumerate(rows):
            row[10:12] = [bits(240), bits(400 - i*.1)]
        count, err = replay.replay(b'', {(0, 32): rows}, 9)
        self.assertEqual(count, 10)
        self.assertLess(err, .001)
        rows[5][11] = bits(400)
        self.assertGreater(replay.replay(b'', {(0, 32): rows}, 9)[1], .4)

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
