import struct
import unittest

from check_minigames import check_claim, checksum, compare, compare_puzzle, records
from check_recovery import crc32c


def fixture(*offsets):
    data = bytearray(0x89b00)
    for offset, size in ((0, 0x6b84), (0x6b88, 0x38f4)):
        crc = crc32c(bytes(size))
        for player in range(4):
            struct.pack_into('<I', data, 0xa0 + player * 0xa480 + offset, crc)
    data[0x50340] = 4
    for offset in offsets:
        data[0x5033c+offset] = 1
    struct.pack_into('<I', data, 0x5033c, checksum(data[0x50340:0x52c30]))
    struct.pack_into('<I', data, 0x52c30, checksum(data[0x52c34:0x53424]))
    return data


class MinigameTest(unittest.TestCase):
    def test_checksum(self):
        self.assertEqual(checksum(b'123456789'), 0x765e7680)
        bad = fixture()
        bad[0x52c2f] ^= 1
        with self.assertRaisesRegex(ValueError, "minigame block"):
            records(bad)

    def test_last_resident(self):
        after = fixture(0x47, 0x27a7, 0x27cb, 0x28a3, 0x28b3, 0x28c3, 0x28d3, 0x28e3, 0x28f3)
        self.assertEqual(compare(fixture(), after, 4), 9)

    def test_unexpected_changes(self):
        before = fixture()
        with self.assertRaisesRegex(ValueError, "No minigame"):
            compare(before, before)
        with self.assertRaisesRegex(ValueError, "Another resident"):
            compare(before, fixture(0x48, 0x28b0))

    def test_separate_puzzle_block(self):
        before = fixture()
        after = fixture(0x28f8)
        self.assertEqual(compare_puzzle(before, after), 1)
        with self.assertRaisesRegex(ValueError, "Puzzle League data"):
            compare(before, after)
        after[0x53423] ^= 1
        with self.assertRaisesRegex(ValueError, "Puzzle League checksum"):
            compare_puzzle(before, after)

    def test_coupon_collection(self):
        def balance(wallet, pending):
            data = fixture()
            for slot, value in enumerate((wallet, 0, 0, 0, pending, 0)):
                word = (0x8f187432 + value).to_bytes(4, 'little')
                struct.pack_into('<4sHBB', data, 0x8dbc+8*slot, word, 0, 28, (sum(word)+0xba) & 255)
            struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0xa520]))
            return data

        before, after = balance(14, 2), balance(16, 0)
        self.assertEqual(check_claim(before, after), 2)
        for wrong in (before, balance(16, 2), balance(18, 0)):
            with self.assertRaisesRegex(ValueError, 'pending'):
                check_claim(before, wrong)
        with self.assertRaisesRegex(ValueError, 'pending'):
            check_claim(after, after)
