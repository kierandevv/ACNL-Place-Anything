import struct
import unittest

from check_cold_slides import EMPTY, TABLE, TABLE_Z, check_trace, reservations


def far_pickup():
    rows = []
    for room in (94, 99):
        rows.append([0, 0, room, 0xffffffff])
    for t in range(790):
        clip = 167 if 712 <= t < 742 else 12
        pocket = 0x2a95 if t >= 714 else EMPTY
        actor = 123 if 4 <= t < 721 else 0
        pos = struct.unpack('<3I', struct.pack('<3f', 1312, 136, 944)) if actor else (0, 0, 0)
        rows.append([0x2a95, t+2, 0, t, 2048 if 710 <= t < 714 else 0, pocket, clip,
                     15, 0, 456 if t >= 3 else 0, actor, *pos, TABLE_Z, 0 if actor else 999])
    return rows


class ColdSlides(unittest.TestCase):
    def test_far_pickup(self):
        rows = far_pickup()
        check_trace(list(map(tuple, rows)), 0x2a95, 40, 15, 1)
        for sample, field, bad in ((4, 13, TABLE_Z), (20, 13, TABLE_Z), (520, 9, 0), (523, 15, 1),
                                   (712, 6, 166), (714, 5, TABLE), (721, 10, 123)):
            with self.subTest(sample=sample, field=field):
                damaged = far_pickup()
                damaged[sample+2][field] = bad
                with self.assertRaises(ValueError):
                    check_trace(list(map(tuple, damaged)), 0x2a95, 40, 15, 1)

    def test_reservations(self):
        initial = {'Player 1 pockets': bytes(80), 'Player 1 dresser': struct.pack('<I', EMPTY)*180}
        changed = reservations(initial, 0x2a95)
        self.assertEqual(struct.unpack_from('<II', changed['Player 1 dresser'], 632), (0x2a95, TABLE))
        with self.assertRaises(ValueError):
            reservations(changed, 0x2a95)
