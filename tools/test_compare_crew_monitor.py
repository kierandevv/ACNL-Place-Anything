import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_crew_monitor import CUE, RATE, requests, measure, durations


@unittest.skipIf(np is None, 'Recording checks require NumPy')
class CrewMonitor(unittest.TestCase):
    def test_replacement_without_silence(self):
        rows = [[0]*16 for _ in range(15)]
        for i in range(2, 12):
            slot = 8 if i < 9 else 9
            rows[i][slot] = CUE
            rows[i][slot+2] = 1 if i < 5 else 2 if i < 9 else 3
        self.assertEqual(requests(rows, 1, 14), [(2, 3), (5, 4), (9, 3)])

    def test_silent_window(self):
        events = [(24*i, 12) for i in range(12)]
        starts = [(round(t*.033426*RATE), None) for t, _ in events]
        audio = np.full((10*RATE, 2), 300, dtype=np.int16)
        self.assertEqual(measure(audio, events, starts), 300)
        audio[4*RATE:5*RATE] = 0
        with self.assertRaises(ValueError):
            measure(audio, events, starts)

    def test_duration_groups(self):
        events = [(24*i, 10+2*(i%7)) for i in range(91)]
        sounds = [(0, range(round((.290+.063*(i%7))*RATE))) for i in range(92)]
        self.assertEqual(durations(sounds, events)[0], 91)
        with self.assertRaises(ValueError):
            durations(sounds[:-1], events)
        with self.assertRaises(ValueError):
            durations(sounds, events[::-1])
