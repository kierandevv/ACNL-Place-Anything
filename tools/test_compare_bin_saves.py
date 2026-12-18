import struct
import unittest

from compare_bin_saves import EMPTY, expected_inventory, live


class BinSaveTest(unittest.TestCase):
    def test_only_target_slots_change(self):
        pockets = bytearray(80)
        struct.pack_into('<4I', pockets, 48, 0x2c46, 0x2e71, 0x2c4b, 0x3039)
        pockets[70] = 1
        initial = {'Player 1 pockets': bytes(pockets),
                   'Player 1 dresser': struct.pack('<I', EMPTY)*180,
                   'Player 2 pockets': bytes(range(80))}
        for removed in (False, True):
            for outside in (False, True):
                result = expected_inventory(initial, 0x2bf8, removed, outside)
                bag = result['Player 1 pockets']
                self.assertEqual(bag[:48], pockets[:48])
                self.assertEqual(bag[64:], pockets[64:])
                self.assertEqual(struct.unpack_from('<II', bag, 48),
                                 (EMPTY if outside else 0x2bf8, 0x2e71))
                self.assertEqual(struct.unpack_from('<II', bag, 56),
                                 (EMPTY, EMPTY) if removed else (0x2c4b, 0x3039))
                self.assertEqual(result['Player 2 pockets'], initial['Player 2 pockets'])
                dresser = list(struct.unpack('<180I', result['Player 1 dresser']))
                self.assertEqual(dresser.pop(159), 0x2bf8 if outside else EMPTY)
                self.assertEqual(dresser, [EMPTY]*179)
        self.assertEqual(initial['Player 1 pockets'], pockets)
        initial['Player 1 dresser'] = bytes(720)
        with self.assertRaisesRegex(ValueError, 'initial'):
            expected_inventory(initial, 0x2bf8, False, True)

    def test_reload_rejects_transient_duplicates(self):
        rows = [[0x2bf5, t, 0x2bf5, 0, EMPTY, EMPTY, 0x7fffffff, 0,
                 0, 999, 0, 0x2e71, 0, 0, 6, 1] for t in range(2300)]
        live(rows, 0x2bf5, 889)
        for field, value in ((2, EMPTY), (4, 0x2c4b), (6, 0xffffffff),
                             (8, 1), (10, 0x2bf5), (11, EMPTY)):
            before = rows[940][field]
            rows[940][field] = value
            with self.assertRaisesRegex(ValueError, '940'):
                live(rows, 0x2bf5, 889)
            rows[940][field] = before

    def test_cancel_cannot_commit(self):
        rows = [[0x2bf8, t, EMPTY, 42 if 749 <= t < 926 else 0, 0x2c4b, 0x3039,
                 0xffffffff, 0, 1, 159, 0x2bf8, 0x2e71, 0, 0, 6, 1]
                for t in range(1800)]
        rows[1560][7] = 8
        for t in range(483):
            rows[t][2] = 0x2c46 if t < 330 else 0x2bf8
            rows[t][6] = 0x7fffffff
            rows[t][8:11] = [0, 999, 0]
        live(rows, 0x2bf8, 886)
        rows[922][12:14] = [0xc000, 1]
        with self.assertRaisesRegex(ValueError, 'selection'):
            live(rows, 0x2bf8, 886)
