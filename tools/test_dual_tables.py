import unittest

from check_dual_tables import verify_bank_route


def sample(t, live, slots, selected=1):
    row = [0]*64
    row[3] = t
    row[10], row[11] = live & 0xffffffff, live >> 32
    row[30] = len(slots)
    for slot, pool in slots.items():
        row[45 + slot//16] |= pool << (2*(slot % 16))
    row[49] = int(selected == 2)
    row[60] = 3 if selected == 3 else 1
    return row


class BankTraceTests(unittest.TestCase):
    def test_release_and_replacement(self):
        rows = [sample(0, 1 << 45, {37: 2}, 2),
                sample(1, 0, {37: 2}),
                sample(2, 1 << 21, {3: 3}, 3)]
        verify_bank_route(rows)
        for field in (30, 45, 60):
            bad = [r.copy() for r in rows]
            bad[2][field] ^= 2
            with self.assertRaises(ValueError):
                verify_bank_route(bad)

    def test_invalid_lifetime(self):
        first = sample(0, 1, {17: 1})
        for second in (sample(1, 1, {17: 2}, 2), sample(1, 0, {}),
                       sample(1, 0, {17: 1}), sample(1, 1, {38: 1})):
            with self.assertRaises(ValueError):
                verify_bank_route([first, second])
