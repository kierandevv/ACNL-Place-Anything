import struct
import unittest

from check_stream_order import stop_matches
from check_stream_reuse import eviction_runs


class WalkChecks(unittest.TestCase):
    def setUp(self):
        self.row = [0]*64
        self.row[5] = struct.unpack('<I', struct.pack('<f', 1600))[0]
        self.row[6] = self.row[12] = 0xe739cfff
        self.row[8] = self.row[13] = 0xf0f0
        self.pieces = {}
        for i in range(4):
            self.row[48+i] = 0x1ffff
            for j in range(2):
                child = 4+2*i+j
                self.pieces[child] = (0, 0, 0, 0, 1+j)
                self.row[48+child] = i | (j << 16)
        self.assertTrue(stop_matches(self.row, True, self.pieces))

    def test_full_count_but_fan_instead_of_device(self):
        self.row[6] = self.row[12] = 0xe739edff
        self.assertFalse(stop_matches(self.row, True, self.pieces))

    def test_still_loading(self):
        self.row[13] ^= 1 << 15
        self.assertFalse(stop_matches(self.row, True, self.pieces))

    def test_wrong_power_or_link(self):
        for word, change in [(52, 1 << 16), (55, 1), (48, 1)]:
            row = self.row.copy()
            row[word] ^= change
            self.assertFalse(stop_matches(row, True, self.pieces))

    def test_two_tables_share_a_link(self):
        self.row[54:56] = self.row[52:54]
        self.assertFalse(stop_matches(self.row, True, self.pieces))

    def test_evictions_require_both_flags_and_include_tail(self):
        evict = (1 << 31) | 53
        events = [evict, evict, 53, evict, 1 << 31, evict, evict, evict]
        self.assertEqual(list(eviction_runs([[0]*62+[e] for e in events])), [2, 1, 3])
