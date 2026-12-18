import unittest

from compare_bank import LIMIT, MODELS, WALLET, balance, cold, compare, transfers


class BankTests(unittest.TestCase):
    def test_balances_are_independent(self):
        row = [0]*16
        row[4], row[5], row[11] = WALLET, 0, 98000
        balance(row, WALLET, 0)
        for field in (4, 5, 11):
            row[field] += 1
            with self.assertRaisesRegex(ValueError, 'Balance'):
                balance(row, WALLET, 0)
            row[field] -= 1

    def test_deposit_clamps_and_debits_once(self):
        rows = [[0]*16 for _ in range(4000)]
        for t, row in enumerate(rows):
            row[1], row[8], row[11] = t, 14, 98000
            row[3] = 55 if 1062 <= t < 1336 else 56 if 2482 <= t < 2736 else 0
            delta = 0 if t < 1325 else 99 if t < 2725 else -24
            row[4], row[5] = WALLET-delta, LIMIT-99+delta
        transfers(rows, 921, MODELS[1])
        for tick, field in ((1325, 4), (1326, 5), (2725, 3), (2726, 8)):
            rows[tick][field] += 1
            with self.assertRaises(ValueError):
                transfers(rows, 921, MODELS[1])
            rows[tick][field] -= 1

    def test_standing_handoff_and_sound(self):
        house = [[0]*16 for _ in range(900)]
        house[740][14] = 98
        house[741][14] = 15
        house[742][6] = house[743][6] = 0x1000960
        town = [r[:] for r in house]
        town[740][14] = 196
        self.assertEqual(compare(house, town), [])
        town[741][14] = 6
        with self.assertRaisesRegex(ValueError, 'action'):
            compare(house, town)
        town[741][14] = 15
        town[743][6] = 0
        self.assertEqual(compare(house, town), [743])
        town[742][6] = 0
        with self.assertRaisesRegex(ValueError, 'Sound'):
            compare(house, town)

    def test_coupon_withdrawal_after_boot(self):
        rows = [[MODELS[1], t, 0x7ffe, 56 if 1082 <= t < 1336 else 0,
                 WALLET if t < 1325 else WALLET+9000, 9000 if t < 1325 else 0,
                 0xffffffff, 0, 1, 159, MODELS[1], 98000, 11, 0, 6, 0]
                for t in range(2240)]
        rows[2000][7] = 8
        cold(rows, MODELS[1], 925)
        for t, field, value in ((240, 5, 0), (1325, 4, WALLET), (1500, 12, 14),
                                (1800, 8, 0), (2000, 7, 0)):
            before = rows[t][field]
            rows[t][field] = value
            with self.assertRaises(ValueError):
                cold(rows, MODELS[1], 925)
            rows[t][field] = before

    def test_coupon_exchange_debits_once(self):
        rows = [[0]*16 for _ in range(4000)]
        for t, row in enumerate(rows):
            row[1], row[8], row[11] = t, 12 if t < 1465 else 9, 98000
            row[3] = 59 if 1252 <= t < 1476 else 56 if 2482 <= t < 2736 else 0
            row[4] = WALLET if t < 2725 else WALLET+123
            row[5] = 0 if t < 1465 else 9000 if t < 2725 else 8877
        transfers(rows, 922, MODELS[0])
        rows[1466][8] = 6
        with self.assertRaisesRegex(ValueError, 'Coupon'):
            transfers(rows, 922, MODELS[0])
