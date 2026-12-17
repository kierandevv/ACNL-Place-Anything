import unittest
from unittest.mock import patch

import catalog


class CatalogTest(unittest.TestCase):
    def test_probe(self):
        table = bytearray(60)
        table[17], table[23], table[25] = 35, 0x81, 3
        table[47], table[53], table[55] = 1, 1, 0x40
        rows = [('2000', 'large trial', ''), ('2001', 'wall', '')]
        probe = bytes([4, 1, 35, 3, 13, 0, 1, 0x40])
        catalog.check_probe(table, rows, probe)
        for bad in (probe[:-1], probe + b'x', probe[4:] + probe[:4], probe[:-1] + b'!'):
            with self.assertRaises(ValueError):
                catalog.check_probe(table, rows, bad)

    def test_boundaries(self):
        for kind in (0, 0x56, 255):
            self.assertEqual(catalog.gate(kind, 0x40, 2), 'invalid')
        for high in range(16):
            for low in range(16):
                expected = 'wall' if high in (4, 5) else (
                    'unknown shape' if low > 4 else 'large trial' if low else 'candidate')
                self.assertEqual(catalog.gate(0x55, high << 4 | 15, 0xF0 | low), expected)

    def test_unknown_table(self):
        with self.assertRaises(ValueError):
            catalog.audit(b'')

    def test_large_trial(self):
        self.assertEqual(catalog.gate(35, 4, 1, 0x2C81), 'large trial')
        self.assertEqual(catalog.gate(35, 4, 2, 0x2C81), 'large trial')
        self.assertEqual(catalog.gate(35, 0x40, 1, 0x2C81), 'wall')
        self.assertEqual(catalog.gate(35, 4, 1, 0x29DF), 'large trial')
        self.assertEqual(catalog.gate(16, 4, 1, 0x29E2), 'large trial')

    def test_family(self):
        self.assertEqual(catalog.interaction(3, 0), 'one-shot trigger')
        self.assertEqual(catalog.interaction(4, 0), 'one-shot trigger')
        for kind in (8, 9):
            self.assertEqual(catalog.interaction(kind, 0), 'opening and closing')
        for kind in range(23, 27):
            self.assertEqual(catalog.interaction(kind, 0), 'regular dresser')
        self.assertEqual(catalog.interaction(17, 0), 'front seat')
        self.assertEqual(catalog.interaction(15, 0), 'corner seat')
        self.assertEqual(catalog.interaction(15, 1), 'check actor')
        self.assertEqual(catalog.interaction(18, 0), 'side-entry seat')
        self.assertEqual(catalog.interaction(19, 0), 'front and side seat')
        self.assertEqual(catalog.interaction(19, 1), 'front seat')
        self.assertEqual(catalog.interaction(61, 0, 0x26), 'effect with point light')
        self.assertEqual(catalog.interaction(61, 0, 0x0E), 'effect without point light')
        self.assertEqual(catalog.interaction(1, 0, 0x26), 'light candidate')
        self.assertEqual(catalog.interaction(1, 0, 0x16), 'light candidate')
        self.assertEqual(catalog.interaction(1, 0, 6, 256), 'check decoration effect')
        self.assertEqual(catalog.interaction(1, 0, 6), 'decoration')
        self.assertEqual(catalog.interaction(35, 2), 'double bed')
        self.assertEqual(catalog.interaction(39, 0), 'music player')
        self.assertEqual(catalog.interaction(41, 0), 'broadcast')

    def test_tabletop(self):
        for kind in (0x20, 0x3f):
            self.assertEqual(catalog.tabletop(kind, 0), 'upper candidate')
            self.assertEqual(catalog.tabletop(kind, 1), '2x1 upper trial')
            self.assertEqual(catalog.tabletop(kind, 2), '2x2 upper trial')
        self.assertEqual(catalog.tabletop(0x10, 2), 'support candidate')
        self.assertFalse(catalog.tabletop(0x40, 0))
        self.assertFalse(catalog.tabletop(0, 0))

    def test_class_rules(self):
        for lines in (['bad rule'], ['ACNL_CLASS(0, Bed, "bed")'],
                      ['ACNL_CLASS(35, Bed, "bed")'] * 2):
            with self.assertRaises(ValueError):
                catalog.read_classes(lines)

    def test_representatives(self):
        rows = [('1', 'candidate', 'untested', 1, 0, 'light', ''),
                ('2', 'candidate', 'observed', 1, 0, 'light', ''),
                ('3', 'candidate', 'untested', 1, 0, 'light', 'top'),
                ('4', 'candidate', 'untested', 1, 0, 'decoration', ''),
                ('5', 'wall', 'untested', 1, 0, 'light', '')]
        groups = list(catalog.representatives(rows))
        self.assertEqual(len(groups), 3)
        self.assertEqual(groups[1][4:], (2, 1, '2', 'observed'))
        self.assertEqual([r[1] for r in catalog.test_order(rows)], ['3', '4', '2', '1', '5'])

    def test_queue(self):
        rows = [('a', 'candidate', 'untested', 1, 0),
                ('b', 'candidate', 'untested', 1, 0),
                ('c', 'large trial', 'untested', 1, 1),
                ('d', 'candidate', 'observed', 1, 0),
                ('e', 'wall', 'untested', 2, 0),
                ('f', 'candidate', 'untested', 2, 0),
                ('g', 'candidate', 'untested', 2, 0)]
        queue = catalog.test_order(rows)
        self.assertEqual([r[1] for r in queue], list('cfdabge'))
        self.assertEqual([r[0] for r in queue], ['new combination'] * 2 +
                         ['regression'] + ['individual check'] * 3 + ['deferred'])
        self.assertCountEqual([r[1:] for r in queue], rows)

    def test_rows(self):
        # Synthetic records only. No game files needed for this test.
        data = bytearray((catalog.LAST - 0x2000 + 1) * 30)
        for item in range(catalog.FIRST, catalog.LAST + 1):
            start = (item - 0x2000) * 30
            data[start + 10] = 5
            data[start + 17] = 1
        data[start + 25] = 0x40
        with patch.object(catalog, 'SHA256', catalog.hashlib.sha256(data).hexdigest()):
            with patch.dict(catalog.CLASSES, clear=True):
                with self.assertRaisesRegex(ValueError, 'Unmapped furniture class'):
                    catalog.audit(data)
            rows = catalog.audit(data)
        self.assertEqual(len(rows), 1773)
        self.assertEqual(rows[0], ('29DF', 'candidate', catalog.OBSERVED[0x29DF]))
        self.assertEqual(rows[-1], ('30CB', 'wall', 'untested'))
        self.assertEqual(sum(r[2] != 'untested' for r in rows), len(catalog.OBSERVED))


if __name__ == '__main__':
    unittest.main()
