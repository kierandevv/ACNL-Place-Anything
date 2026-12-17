"""Synthetic game-thread samples. No personal game data."""
import unittest

from endurance import AUDIO, CUSHION, DOOR, EMPTY, MIX, audit


def door_trace():
    data = bytearray()
    for i in range(1, 401):
        empty = i == 230
        count = 0 if empty else 32
        data += DOOR.pack(1, i, (i*9000000 + 0xf0000000) & 0xffffffff, 1, 6,
                          count, count, count, 32, 761688, 761068, 172032, 172032,
                          544928, 402924, int(not empty), 14, 0)
    return data


def mix_trace():
    data = bytearray()
    for i in range(600):
        pocket = 465 <= i < 475
        count = 31 if pocket else 32
        turn = 1 if 35 <= i < 465 else 0
        pulled = 120 <= i < 200
        data += MIX.pack(121+i, i, i*6000000, 1, 6, count, count, count, count,
                         154020, 150748, 65280, 67840, 7, 2, 2 if i < 300 else 1, 8,
                         0 if pocket else CUSHION, 40, 30 if pulled else 31, turn,
                         CUSHION if pocket else EMPTY, 10 if i == 475 else 0,
                         1296, 974 if i == 599 else 1007 if pulled else 1039, 0, 0)
    return data


class EnduranceTests(unittest.TestCase):
    def test_clock_wrap_and_unload(self):
        trace = door_trace()
        self.assertEqual(audit(trace)["intervals"], 334)
        for field in (5, 8, 9, 11, 12, 16, 17):
            bad = trace.copy()
            bad[229*DOOR.size+field*4] ^= 1
            with self.assertRaises(ValueError):
                audit(bad)

    def test_incomplete_or_repeated_capture(self):
        data = door_trace()
        for trace in (b"", data[:-1], data+data):
            with self.assertRaises(ValueError):
                audit(trace)
        with self.assertRaises(ValueError):
            audit(data, minimum=2)

    def test_delayed_lamp(self):
        first = door_trace()
        second = door_trace()
        for i in range(400):
            second[i*DOOR.size] = 2
        with self.assertRaises(ValueError):
            audit(first+second, blocked=True)
        for i in range(16):
            second[i*DOOR.size+15*4] = 0
        self.assertEqual(audit(first+second, blocked=True)["cycles"], 2)
        for i in range(16, 65):
            second[i*DOOR.size+15*4] = 0
        with self.assertRaises(ValueError):
            audit(first+second, blocked=True)

    def test_audio_unload(self):
        data = bytearray()
        for sample in DOOR.iter_unpack(door_trace()):
            row = list(sample)
            row[15] *= 2
            data += AUDIO.pack(*row, *((7, 2, 8) if row[5] else (0, 0, 0)))
        self.assertEqual(audit(data, audio=True)["cycles"], 1)
        silent = data.copy()
        for i in range(229):
            silent[i*AUDIO.size + 18*4] = 0
        with self.assertRaises(ValueError):
            audit(silent, audio=True)
        data[229*AUDIO.size + 18*4] = 7
        with self.assertRaises(ValueError):
            audit(data, audio=True)

    def test_interaction_checks(self):
        data = mix_trace()
        self.assertEqual(audit(data, True)["stereo_playing"], 600)
        for tick, field in ((70, 20), (148, 19), (238, 24), (465, 21), (475, 22),
                            (599, 8), (599, 15), (200, 16)):
            bad = data.copy()
            bad[tick*MIX.size+field*4] ^= 1
            with self.assertRaises(ValueError):
                audit(bad, True)
