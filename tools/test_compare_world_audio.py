import unittest

from compare_world_audio import attacks, dense, notes, walk, WORD, FLOAT


def bits(x):
    return WORD.unpack(FLOAT.pack(x))[0]


class WorldAudioTests(unittest.TestCase):
    def test_bindings(self):
        rows = []
        for t in range(2300):
            count = 0 if 800 <= t < 1100 else 32
            rows.append([count, t, count, 0, count, 0, count, 0, 0, 0, (1 << count)-1])
        dense(rows)
        for field in (2, 3, 7, 10):
            rows[1750][field] ^= 1
            with self.assertRaises(ValueError):
                dense(rows)
            rows[1750][field] ^= 1

    def test_listener(self):
        rows = [[0]*16 for _ in range(1800)]
        for t in range(1040, 1280):
            x = (t - 1040) % 80 - 40
            r = rows[t]
            r[0], r[2], r[3], r[6], r[13] = 0x2c3f, 0x7ffe, bits(240+x), 0x1000829, 2
            rows[t+1][8] = bits(-x)
        rows[1641][2] = 0x2c3f
        walk(rows, 240)
        rows[1050][8] = rows[1051][8]
        with self.assertRaises(ValueError):
            walk(rows, 240)

    def test_attacks(self):
        rows = [[0]*16 for _ in range(1800)]
        for t in range(640, 1640):
            r = rows[t]
            r[0], r[2], r[13] = 0x2ab7, 0x7ffe, 2
            r[6] = int(t < 1600 and (t-640) % 120 in range(1, 16))
        rows[1641][2] = 0x2ab7
        self.assertEqual(notes(rows, 0x2ab7), [15]*8)
        rows[641][6] = 0
        with self.assertRaises(ValueError):
            notes(rows, 0x2ab7)

    def test_paired_clock(self):
        rows = [[0]*16 for _ in range(1040)]
        for t in range(640, 940):
            r = rows[t]
            r[0], r[2], r[13] = 0x2be3, 0x7ffe, 2
            r[7] = int(t % 60 in range(40, 45))
            r[10] = (t-641) % 60
            r[6] = int(r[10] < 10)
        rows[941][2] = 0x2be3
        town = [r.copy() for r in rows]
        attacks(rows, town, 0x2be3, 940)
        for field in (5, 6, 7, 10, 12, 15):
            town[701][field] ^= 1
            with self.assertRaises(ValueError):
                attacks(rows, town, 0x2be3, 940)
            town[701][field] ^= 1
