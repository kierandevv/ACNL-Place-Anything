import struct
import unittest
from unittest.mock import Mock

from check_obstacle_recovery import NEARBY
from check_north_return import turnover
from check_row_reversals import return_tick, reversed_input
from check_dual_tables import (changed_requests, native_opening, near_gaps, read_openings,
                               verify_bank_route, verify_tv_source, visitor_checks)


def sample(t, live, slots, selected=1):
    row = [0]*64
    row[3] = t
    row[10], row[11] = live & 0xffffffff, live >> 32
    row[30] = len(slots)
    for slot, pool in slots.items():
        row[45 + slot//16] |= pool << (2*(slot % 16))
    row[49] = int(selected == 2)
    row[60] = 3 if selected == 3 else 1
    return row


class ReplacementTests(unittest.TestCase):
    def test_programme_change_requires_exact_source_and_timeline(self):
        rows = [sample(t, 0, {}) for t in range(567, 573)]
        for i, row in enumerate(rows):
            row[8] = struct.unpack('<I', struct.pack('<f', 1008.0))[0]
            row[9] = i % 3
            row[31] = 1 if i < 3 else 2
            row[62] = ((255 if i < 3 else 14) << 24) | (12 << 16) | 1
        verify_tv_source(rows, handoff=570, programme=(255, 14))
        for field, value in ((31, 1), (9, 3), (62, rows[2][62]), (62, 14 << 24 | 1)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                changed = [r[:] for r in rows]
                changed[3][field] = value
                verify_tv_source(changed, handoff=570, programme=(255, 14))

    def test_tv_audio_missing_duplicate_or_changed(self):
        rows = [sample(t, 0, {}) for t in range(566, 573)]
        for row in rows[1:]:
            row[8] = struct.unpack('<I', struct.pack('<f', 1008.0))[0]
            row[31] = 1
            row[62] = (12 << 16) | 1
        verify_tv_source(rows)
        for index, value in ((8, 0), (31, 0), (31, 2), (62, 0), (62, 12 << 16 | 2), (62, 1)):
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                bad = [row[:] for row in rows]
                bad[3][index] = value
                verify_tv_source(bad)
        # A one-poll picture loss at 569 missed audio at 570 and 571.
        rows[4][62] = rows[5][62] = 12 << 16
        with self.assertRaises(ValueError):
            verify_tv_source(rows, [(569, 45, 1)])
        rows[6][31] = 2
        verify_tv_source(rows, [(569, 45, 1)])

    def test_reversing_towards_distant_table(self):
        self.assertEqual(reversed_input(3636, True, 1034), 0x40000000)
        self.assertEqual(reversed_input(3636, False, 1034), 0x80000000)
        self.assertEqual(reversed_input(3849, False, 721), 0)
        rows = [None]*3582 + [sample(i, 0, {}) for i in range(3582, 3585)]
        rows[3582][20] = 15
        rows[3582][26] = 7  # Lamp not ready.
        rows[3583][20] = 13
        rows[3583][26] = 15  # Incomplete drawing even though ready.
        self.assertIsNone(return_tick(rows))
        rows[3584][20] = rows[3584][26] = 15
        self.assertEqual(return_tick(rows), 3584)

    def test_same_record_reload_window(self):
        # Count a short reload across each mask word. A separate first
        # admission and a return exactly at the cutoff are not short.
        pair = (1 << 33) | (1 << 28)
        rows = [sample(t, live, {}) for t, live in (
            (10, pair), (11, 0), (12, 1), (23, pair | 1), (24, 1), (84, pair | 1))]
        self.assertEqual(turnover(rows), (5, [(28, 11, 23), (33, 11, 23)]))
        self.assertEqual(turnover(rows, window=12), (5, []))

    def test_nearby_masks(self):
        for z in range(0, 97):
            expected = set()
            for group in range(6):
                for column, offset in enumerate((0, 0, 0, 1, 2, 2, 2, 2)):
                    if abs(21 + 4*group + offset - z) <= 3:
                        expected.add(group*8 + column)
            self.assertEqual(NEARBY.get(z, 0), sum(1 << k for k in expected))

    def test_visitor_poll_budget(self):
        rows = [[0]*64 for _ in range(4)]
        for i, count in enumerate((8, 9, 9, 10)):
            rows[i][31] = count
        self.assertEqual(visitor_checks(rows), 2)
        for bad in (8, 11):
            rows[-1][31] = bad
            with self.assertRaises(ValueError):
                visitor_checks(rows)

    def test_clearance_and_child_row(self):
        rows = []
        for tick, z in ((4199, 23), (4200, 22), (4201, 23), (4620, 27)):
            row = sample(tick, 0, {})
            row[7] = struct.unpack('<I', struct.pack('<f', z*32.0))[0]
            row[19] = 0xffffffff ^ (3 << 10 | 3 << 18)
            row[20] = 0xffff
            rows.append(row)
        self.assertEqual(near_gaps(rows, 10, 18, 4620),
                         {10: [4200, 4201, 4620], 11: [4201, 4620], 18: [4620], 19: [4620]})

    def test_changed_full_request(self):
        rows = [[0]*64 for _ in range(2525)]
        rows[2520][56] = 0xc02a0908
        rows[2521][56] = 0x40290800
        rows[2522][56] = 0xc0290935  # Model pressure, not a full registry.
        rows[2523][56] = 0xc0290808
        rows[2524][56] = 0x40290800
        self.assertEqual(changed_requests(rows), [(2520, 9, 8)])


class BankTraceTests(unittest.TestCase):
    def test_release_and_replacement(self):
        rows = [sample(0, 1 << 45, {37: 2}, 2),
                sample(1, 0, {37: 2}),
                sample(2, 1 << 21, {3: 3}, 3)]
        verify_bank_route(rows)
        for field in (30, 45, 60):
            bad = [r.copy() for r in rows]
            bad[2][field] ^= 2
            with self.assertRaises(ValueError):
                verify_bank_route(bad)

    def test_invalid_lifetime(self):
        first = sample(0, 1, {17: 1})
        for second in (sample(1, 1, {17: 2}, 2), sample(1, 0, {}),
                       sample(1, 0, {17: 1}), sample(1, 1, {38: 1})):
            with self.assertRaises(ValueError):
                verify_bank_route([first, second])


class HeapSnapshotTests(unittest.TestCase):
    def test_alignment_and_order(self):
        trace = Mock()
        trace.read_bytes.return_value = struct.pack(
            '<8I', 4370, 16, 764*1024, 2, 8176, 2048, 512, 4096)
        frames = read_openings(trace)
        self.assertEqual(next(frames), (4370, [(2048, 8176, 10224), (528, 512, 4608)]))
        with self.assertRaisesRegex(ValueError, 'Missing heap'):
            next(frames)

    def test_native_uses_raw_size_and_first_tie(self):
        blocks = [(2048, 8176, 10224), (528, 512, 4608)]
        self.assertEqual(native_opening(blocks), 528)
        self.assertEqual(native_opening(blocks + [(4096, 12272, 16368)]), 528)
        self.assertEqual(native_opening([(0, 168, 512)]), 0)

    def test_invalid_block(self):
        trace = Mock()
        for start, length in ((4096, 256), (8192, 764*1024), (152, 120)):
            trace.read_bytes.return_value = struct.pack(
                '<8I', 4370, 0, 764*1024, 2, 512, 4096, start, length)
            with self.assertRaisesRegex(ValueError, 'Invalid free block'):
                next(read_openings(trace))
