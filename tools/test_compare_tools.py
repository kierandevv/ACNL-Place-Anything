import unittest

from compare_tools import SPAN, controls, interactions


def sample(town, pickup=False, free=False):
    rows = [[0]*16 for _ in range(SPAN)]
    for t, row in enumerate(rows):
        row[0] = 0x2c40
        row[1] = t
        row[6] = 0x3359
        row[7] = int(t >= 265 and not (town and 286 <= t < 651))
        row[8] = int(t < 138 or t >= (456 if pickup else 991))
        row[9] = int(138 <= t < (463 if pickup else 998))
        row[14] = int(town and not row[7])
        row[15] = (2048 if pickup else 1) if 455 <= t < 460 else 0
        row[3] = 73 if free else 6
        row[4] = 37 if pickup else 159
        row[11] = int(not free and not pickup and 461 <= t < 826)
    return rows


class ToolTest(unittest.TestCase):
    def test_switch_and_pickup(self):
        for pickup in (True, False):
            interactions(sample(False, pickup), sample(True, pickup), 0x2c40, 0x3359, pickup)

    def test_no_equipment(self):
        town = sample(True)
        town[455][7] = 1
        with self.assertRaises(ValueError):
            interactions(sample(False), town, 0x2c40, 0x3359, False)

    def test_lost_tool(self):
        town = sample(True, True)
        town[-1][7] = 0
        with self.assertRaises(ValueError):
            interactions(sample(False, True), town, 0x2c40, 0x3359, True)

    def test_tool_away_from_furniture(self):
        before, after = sample(True, free=True), sample(True, free=True)
        controls(before, after, 0x2c40, 0x3359)
        after[456][3] = 196
        with self.assertRaises(ValueError):
            controls(before, after, 0x2c40, 0x3359)
