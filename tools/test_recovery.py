import struct
import unittest

from check_recovery import compare, crc32c, inventories


class RecoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = bytearray(0x89b00)
        for offset, size in ((0, 0x6b84), (0x6b88, 0x38f4)):
            checksum = crc32c(bytes(size))
            for player in range(4):
                struct.pack_into('<I', data, 0xa0 + player * 0xa480 + offset, checksum)
        cls.before = bytes(data)

    def test_reference(self):
        self.assertEqual(crc32c(b'123456789'), 0xe3069283)
        after = bytearray(self.before)
        after[0] = 1
        compare(self.before, after)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            inventories(self.before[:-1])
        with self.assertRaisesRegex(ValueError, 'Identical'):
            compare(self.before, self.before)
        bad = bytearray(self.before)
        bad[0xa4] ^= 1
        with self.assertRaisesRegex(ValueError, 'checksum'):
            compare(self.before, bad)

    def test_changed_records_with_valid_checksums(self):
        for offset, name in ((0x6bd0, 'pockets'), (0x6c1f, 'pockets'), (0x92f0+719, 'dresser')):
            after = bytearray(self.before)
            base = 0xa0 + 3 * 0xa480
            after[base+offset] = 1
            crc = crc32c(after[base+0x6b8c:base+0xa480])
            struct.pack_into('<I', after, base+0x6b88, crc)
            with self.assertRaisesRegex(ValueError, 'Player 4 ' + name):
                compare(self.before, after)


if __name__ == '__main__':
    unittest.main()
