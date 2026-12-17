import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from compare_pose import compare, read_pose


class PoseTests(unittest.TestCase):
    def test_pose_window(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "poses.log"
            original = "1 3 0 0 0 100 0 0 -100 0 0 100 -100 0 -100 -100 0"
            rotated = "2 0 50 0 0 50 100 0 50 -100 0 150 100 0 150 -100 0"
            path.write_text(original + "\n" + rotated)
            first = read_pose(path, 1, 1)
            self.assertEqual(compare(first, read_pose(path, 2, 1)), [0])
            with self.assertRaises(ValueError):
                read_pose(path, 1, 2)
            with self.assertRaises(ValueError):
                read_pose(path, 2, 2)
            path.write_text(rotated.replace("50 100 0", "50 200 0", 1))
            self.assertEqual(compare(first, read_pose(path, 2, 1)), [1])
            path.write_text(original + "\n" + original)
            with self.assertRaises(ValueError):
                read_pose(path, 1, 1)
