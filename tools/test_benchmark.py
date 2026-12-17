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
                         [(5, 8, 120000, 160000, 33.333, 33.333, 33.333, 0, 0, None, None, None, None)] * 2)
        for bad in (b'', record[:-1], b'junk' + record[4:], record[:-4] + bytes(4)):
            with self.assertRaises(ValueError):
                list(benchmark.windows(bad))

    def test_graphics(self):
        header = [0x32425041, 180, 17, 24, 120000, 160000, 268123480, 0]
        ticks = [8937449] * 180
        old = benchmark.WINDOW.pack(0x31425041, *header[1:], *ticks)
        current = benchmark.GRAPHICS_WINDOW.pack(*header, 40, 30, 12, 30, *ticks)
        rows = list(benchmark.windows(old + current))
        self.assertEqual(rows[0][:9], rows[1][:9])
        self.assertEqual(rows[1][-4:], (40, 30, 12, 30))
        for bad in (current[:-1], old + current[:8],
                    benchmark.GRAPHICS_WINDOW.pack(*header, 40, 30, 41, 30, *ticks)):
            with self.assertRaises(ValueError):
                list(benchmark.windows(bad))
