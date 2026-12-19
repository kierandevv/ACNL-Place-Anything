"""Synthetic files only. Keep personal layouts and saves out of fixtures."""
import struct
import unittest

from check_recovery import crc32c
from check_layout import check_buildings, check_town, decode, pending_candidate, fingerprint, resident_key, supports


def make(version=3, index=23, flags=2, pocket=14):
    size = 1816 if version == 5 else 256 if version >= 3 else 46
    body = bytearray(size-4)
    struct.pack_into("<4sII", body, 0, b"PLA"+bytes([version]), 7, 2)
    struct.pack_into("<I6B", body, 12+10*index, 0x12342f28, 65, 69, flags, pocket, 179, 112)
    return body + struct.pack("<I", fingerprint(body))


class LayoutTests(unittest.TestCase):
    def test_resident_keys(self):
        data = bytearray(0x89b00)
        for player in range(1, 5):
            base = 0x5646 + (player-1)*0xa480
            data[base+42] = 10  # Unused slots can still have nonzero metadata.
            with self.assertRaises(ValueError):
                resident_key(data, player)
            data[base+1] = player
            with self.assertRaises(ValueError):
                resident_key(data, player)
            data[base+23] = 1
            self.assertEqual(resident_key(data, player), fingerprint(data[base:base+44]))
        self.assertEqual(len({resident_key(data, n) for n in range(1, 5)}), 4)
        for invalid in (0, 5):
            with self.assertRaises(ValueError):
                resident_key(data, invalid)
        with self.assertRaises(ValueError):
            resident_key(data[:base+43], 4)

    def test_music_boxes(self):
        for item, flags in ((0x21e4, 2), (0x223e, 2), (0x21e3, 2), (0x223f, 2),
                            (0x21e4, 4), (0x223e, 16)):
            body = make(5, 0, flags)[:-4]
            struct.pack_into('<I', body, 12, item)
            data = body + struct.pack('<I', fingerprint(body))
            if 0x21e4 <= item <= 0x223e and flags == 2:
                self.assertEqual(decode(data, 7, 0)[1][179][0], item)
            else:
                with self.assertRaises(ValueError):
                    decode(data, 7, 0)

    def test_building_crc(self):
        garden = bytearray(0x89b00)
        start = 0x4be80
        end = start + 4 + 0x44b8
        struct.pack_into("<I", garden, start, crc32c(garden[start+4:end]))
        garden[end] = 1
        check_buildings(garden)
        garden[end-1] = 1
        with self.assertRaises(ValueError):
            check_buildings(garden)
        with self.assertRaises(ValueError):
            check_buildings(garden[:end-1])

    def test_project_crc(self):
        garden = bytearray(0x89b00)
        start, end = 0x53424, 0x71900
        struct.pack_into("<HBB", garden, 0x6e2b0, 0x1be, 41, 30)
        for state in (0, 1, 4):
            garden[0x6e2a6] = state
            struct.pack_into("<I", garden, start, crc32c(garden[start+4:end]))
            garden[end] ^= 1
            self.assertEqual(check_town(garden), (state, 0xbe, 41, 30) if state else None)
        for offset in (start+4, 0x6e2a6, 0x6e2b3, end-1):
            changed = garden.copy()
            changed[offset] ^= 1
            with self.assertRaisesRegex(ValueError, "Town checksum failed"):
                check_town(changed)
        with self.assertRaises(ValueError):
            check_town(garden[:end-1])

    def test_pending(self):
        payload = make(5, 179) + struct.pack("<II", 21, 42)
        raw = payload + struct.pack("<I", fingerprint(payload))
        dresser = bytes(179*4) + struct.pack("<I", 0x12342f28)
        self.assertEqual(pending_candidate(raw, 7, (21, 42), dresser, 1)[0], 2)
        for stamp, current in [((21, 42), 2), ((21, 42), 3), ((0, 42), 1), ((21, 43), 1)]:
            self.assertIsNone(pending_candidate(raw, 7, stamp, dresser, current))
        for bad, key, shelf in [(raw[:-1], 7, dresser), (raw, 8, dresser),
                                (raw, 7, bytes(720)), (raw + b'x', 7, dresser)]:
            with self.assertRaises(ValueError):
                pending_candidate(bad, key, (21, 42), shelf, 1)

    def test_sizes_and_state(self):
        for version in (1, 2, 3):
            data = make(version, 2)
            self.assertEqual(decode(data, 7, 0), (2, {179: (0x12342f28, 65, 69, 2, 0, 0)}))
        self.assertEqual(decode(make(flags=0xb2, pocket=0x5e), 7, 0)[1][179][-1], 91)

    def test_table(self):
        body = make(4)[:-4]
        for parent in (24, 0, 1, 2, 25):
            struct.pack_into("<I6B", body, 12, 0x2ba3, 65 | 128, 69, 2, 12, 178, parent)
            data = body + struct.pack("<I", fingerprint(body))
            if parent == 24:
                self.assertEqual(supports(data), {178: 179})
                self.assertEqual(decode(data, 7, 0)[1][178], (0x2ba3, 65, 69, 2, 0, 0))
            else:
                with self.assertRaises(ValueError):
                    decode(data, 7, 0)

    def test_last_support(self):
        body = make(5, 179)[:-4]
        struct.pack_into("<I6B", body, 12+10*127, 0x2ba3, 65 | 128, 69, 2, 12, 178, 180)
        data = body + struct.pack("<I", fingerprint(body))
        self.assertEqual(supports(data), {178: 179})
        self.assertEqual(len(decode(data, 7, 0)[1]), 2)
        for broken in (data[:256], data[:-1], make(6), data + bytes(10)):
            with self.assertRaises(ValueError):
                decode(broken, 7, 0)

    def test_invalid_states(self):
        for data in (make(1, 0, 6), make(flags=12), make(flags=0x14), make(pocket=0x60)):
            with self.assertRaises(ValueError):
                decode(data, 7, 0)

    def test_damage_and_wrong_slot(self):
        data = make()
        for key, slot in ((8, 0), (7, 1)):
            with self.assertRaises(ValueError):
                decode(data, key, slot)
        for index in range(len(data)):
            with self.assertRaises(ValueError):
                decode(data[:index], 7, 0)
            broken = data.copy()
            broken[index] ^= 1
            with self.assertRaises(ValueError):
                decode(broken, 7, 0)
