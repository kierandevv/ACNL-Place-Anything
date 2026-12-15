import unittest
from unittest.mock import patch

import catalog


class CatalogTest(unittest.TestCase):
    def test_boundaries(self):
        for kind in (0, 0x56, 255):
            self.assertEqual(catalog.gate(kind, 0x40, 2), 'invalid')
        for high in range(16):
            for low in range(16):
                expected = 'wall' if high in (4, 5) else (
                    'large' if low else 'candidate')
                self.assertEqual(catalog.gate(0x55, high << 4 | 15, 0xF0 | low), expected)

    def test_unknown_table(self):
        with self.assertRaises(ValueError):
            catalog.audit(b'')

    def test_two_cell_trial(self):
        self.assertEqual(catalog.gate(35, 4, 1, 0x2C81), 'two-cell trial')
        self.assertEqual(catalog.gate(35, 4, 2, 0x2C81), 'large')
        self.assertEqual(catalog.gate(35, 0x40, 1, 0x2C81), 'wall')
        self.assertEqual(catalog.gate(35, 4, 1, 0x2C82), 'large')

    def test_rows(self):
        # Synthetic records only. No game files needed for this test.
        data = bytearray((catalog.LAST - 0x2000 + 1) * 30)
        for item in range(catalog.FIRST, catalog.LAST + 1):
            start = (item - 0x2000) * 30
            data[start + 10] = 5
            data[start + 17] = 1
        data[start + 25] = 0x40
        with patch.object(catalog, 'SHA256', catalog.hashlib.sha256(data).hexdigest()):
            rows = catalog.audit(data)
        self.assertEqual(len(rows), 1773)
        self.assertEqual(rows[0], ('29DF', 'candidate', 'untested'))
        self.assertEqual(rows[-1], ('30CB', 'wall', 'untested'))
        self.assertEqual(sum(r[2] != 'untested' for r in rows), len(catalog.OBSERVED))


if __name__ == '__main__':
    unittest.main()
