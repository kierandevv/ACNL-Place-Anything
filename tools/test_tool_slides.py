import unittest

from compare_tool_slides import inventory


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
