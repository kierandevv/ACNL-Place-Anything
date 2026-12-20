import unittest

from check_panel_opening import FULL, METHOD, RESERVE, check_cycle


class PanelOpening(unittest.TestCase):
    def setUp(self):
        self.rows = [[0]*48 for _ in range(600)]
        self.pieces = {}
        self.links = {}
        for i in range(32):
            x, z = 32+i//2, 25
            parent = i if i % 2 else 0
            if parent:
                self.links[i] = i-1
            self.pieces[i] = (0x2a0a if parent else 0x2fe3, x, z)
            self.rows[i+1][16+i] = 17 | x << 8 | z << 16 | parent << 24
        for t, row in enumerate(self.rows):
            row[0:3] = [t, METHOD, 32]
            row[4:6] = [1328, 976] if t < 400 else [2096, 2144]
            row[7] = RESERVE
            row[10] = 32
            if 63 <= t < 400:
                row[3] = FULL
                row[11:15] = [32, 16, 16, FULL]

    def verify(self):
        return check_cycle([tuple(r) for r in self.rows], self.pieces, self.links)

    def test_clear_and_blocked(self):
        self.assertEqual(self.verify(), (63, 0))
        self.rows[0][16] = 20 | 32 << 8 | 25 << 16
        self.rows[0][15] = (32*32+16)*8 << 16 | (25*32+16)*8
        self.assertEqual(self.verify(), (63, 1))
        self.rows[0][15] = 0
        with self.assertRaises(ValueError):
            self.verify()

    def test_missing_decision(self):
        self.rows[15][30] = 0
        with self.assertRaises(ValueError):
            self.verify()

    def test_wrong_parent(self):
        self.rows[4][19] ^= 2 << 24
        with self.assertRaises(ValueError):
            self.verify()

    def test_unlit_lamp(self):
        self.rows[200][13] -= 1
        with self.assertRaises(ValueError):
            self.verify()

    def test_did_not_unload(self):
        self.rows[599][3] = 1
        with self.assertRaises(ValueError):
            self.verify()
