import contextlib
import io
import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    import compare_pcm


@unittest.skipIf(np is None, 'PCM checks require NumPy')
class PcmTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(27)
        self.songs = [rng.normal(size=(3200, 2)) for _ in range(2)]
        self.rooms = [np.pad(song, ((345, 0), (0, 0))) for song in self.songs]

    def check_mix(self):
        with contextlib.redirect_stdout(io.StringIO()):
            compare_pcm.verify(self.songs, self.rooms, 0, rate=100)

    def test_known_delay(self):
        self.check_mix()
        lag, scores = compare_pcm.measure(self.songs[0], self.rooms[0], 0, rate=100)
        self.assertEqual(lag, 345)
        np.testing.assert_allclose(scores, 1)

    def test_isolated_stop(self):
        song = (self.songs[0] * 1000).astype(np.int16)
        room = np.pad(song, ((23, 0), (0, 0)))
        room[353:363, 0] += 10
        delay, tail = compare_pcm.tail_difference(song, room, 2, rate=100)
        self.assertEqual(delay, 23)
        np.testing.assert_array_equal(tail[:, 0], 10)
        np.testing.assert_array_equal(tail[:, 1], 0)
        room[514, 1] += 1
        with self.assertRaises(ValueError):
            compare_pcm.tail_difference(song, room, 2, rate=100)

    def test_wrong_song(self):
        self.rooms.reverse()
        with self.assertRaises(ValueError):
            self.check_mix()

    def test_only_intro_matches(self):
        self.rooms[0][1145:] = self.rooms[1][1145:]
        with self.assertRaises(ValueError):
            self.check_mix()

    def test_one_channel_muted(self):
        self.rooms[0][:, 1] = 0
        with self.assertRaises(ValueError):
            self.check_mix()

    def test_short_recording(self):
        self.songs[1] = self.songs[1][:-1]
        with self.assertRaises(ValueError):
            self.check_mix()
