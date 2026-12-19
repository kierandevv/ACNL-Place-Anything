import struct
import unittest

from check_table_power import contact, layout, FRONT


class PoweredTables(unittest.TestCase):
    def test_front_controls(self):
        blocked = set()
        for n in range(8):
            a, b = layout(n, 0), layout(n, 1)
            for k in range(4, 12):
                self.assertEqual(a[k][:3], b[k][:3])
                self.assertEqual(a[k][4]+b[k][4], 3)
                if a[k][0] in FRONT:
                    self.assertEqual(b[k][3], 0)
                    if a[k][3]:
                        self.assertEqual(a[k][3], 2)
                        blocked.add(a[k][0])
                else:
                    self.assertEqual((a[k][3]+2)%4, b[k][3])
        self.assertEqual(blocked, FRONT)

    def test_player_crosses_to_neighbour(self):
        for x, col in [(1296, 4), (1311.99, 4), (1312, 5), (1322.135, 5)]:
            row = [0]*61 + list(struct.unpack('<II', struct.pack('<ff', x, 1007))) + [32768]
            self.assertEqual(contact(row), col)
        row[63] = 0
        with self.assertRaises(ValueError):
            contact(row)
