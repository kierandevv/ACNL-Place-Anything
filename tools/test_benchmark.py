import unittest
import benchmark


class BenchmarkTest(unittest.TestCase):
    def test_distribution(self):
        samples = [33] * 94 + [50, 51, 60, 80, 100, 110]
        self.assertEqual(benchmark.intervals(samples, 1000), (33, 50, 100, 5, 1))

    def test_windows(self):
        header = [0x31425041, 180, 5, 8, 120000, 160000, 268123480, 0]
        record = benchmark.WINDOW.pack(*header, *([8937449] * 180))
        self.assertEqual(list(benchmark.windows(record * 2)),
                         [(5, 8, 120000, 160000, 33.333, 33.333, 33.333, 0, 0)] * 2)
        for bad in (b'', record[:-1], b'junk' + record[4:], record[:-4] + bytes(4)):
            with self.assertRaises(ValueError):
                list(benchmark.windows(bad))
