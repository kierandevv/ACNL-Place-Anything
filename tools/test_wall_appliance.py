import unittest

from check_wall_appliance import LOOP, switch


class ApplianceTests(unittest.TestCase):
    def test_loop_stop(self):
        rows = [[0]*32 for _ in range(150)]
        for t, row in enumerate(rows):
            row[4] = int(t < 4)
            row[5] = 168 if 2 <= t < 34 else 12
            row[11] = 1
            row[12] = 3 if t < 10 else 0 if t < 91 else 1
            row[17] = LOOP if t <= 10 else 0
            row[18] = 0x10008bd if t == 10 else 0
        switch(rows, 0, 3)
        for t, field, value in ((11, 17, LOOP), (90, 12, 1), (10, 18, 0), (2, 5, 12)):
            old = rows[t][field]
            rows[t][field] = value
            with self.assertRaises(ValueError):
                switch(rows, 0, 3)
            rows[t][field] = old
