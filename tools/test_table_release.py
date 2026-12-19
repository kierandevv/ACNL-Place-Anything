import unittest

from check_table_release import capacity, replay


class TableRelease(unittest.TestCase):
    def test_coalescing_precedes_alignment(self):
        self.assertEqual(capacity([(4096, 8192)]), 0)
        self.assertEqual(capacity([(4096, 8192), (4080, 4096)]), 4096)
        self.assertEqual(capacity([(4096, 8192), (4076, 4092)]), 0)
        with self.assertRaises(ValueError):
            capacity([(4080, 4100), (4096, 8192)])

    def test_tables_need_both_children(self):
        releases = {k: [(k*8192, (k+1)*8192)] for k in (1, 3, 6, 7, 10, 11)}
        results = dict(replay([], releases))
        self.assertEqual(len(results), 25)
        self.assertNotIn((1, 6), results)
        self.assertNotIn((3, 11), results)
        self.assertIn((1, 6, 7), results)
        self.assertIn((3, 10, 11), results)
        self.assertEqual(results[()], 0)
