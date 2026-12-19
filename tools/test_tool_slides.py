import unittest

from compare_tool_slides import inventory, slide


class EquippedTable(unittest.TestCase):
    def test_pocket_ownership(self):
        self.assertEqual(inventory(137, True), (0, 1, 0))
        self.assertEqual(inventory(138, True), (0, 0, 0))
        self.assertEqual(inventory(397, True), (0, 0, 1))
        self.assertEqual(inventory(398, True), (0, 0, 0))
        self.assertEqual(inventory(550, True), (1, 0, 0))
        self.assertEqual(inventory(551, True), (0, 0, 0))
        self.assertEqual(inventory(1178, True), (0, 0, 0))
        self.assertEqual(inventory(1179, True), (0, 0, 1))
        self.assertEqual(inventory(1286, True), (0, 1, 1))
        self.assertEqual(inventory(1286, False), (1, 1, 1))
        self.assertEqual(inventory(1371, True), (1, 1, 1))

    def test_independent_grip(self):
        self.assertEqual(slide(27, True), (0x40000201, 159, 2))
        self.assertEqual(slide(29, True), (0x40000201, 162, 2))
        self.assertEqual(slide(36, True), (513, 159, 2))
        self.assertEqual(slide(36, False), (1, 163, 4))
        self.assertEqual(slide(160+29, True), (0x80000201, 160, 2))
        self.assertEqual(slide(160+36, True), (0, 159, 2))
        self.assertEqual(slide(160+61, True), (0, 12, 2))
        self.assertEqual(slide(320+46, True), (0, 159, 2))
