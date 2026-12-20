import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from check_tv_schedule import check_pair
    from check_tv_weather import forecast, song_changes


def trace():
    data = [[0]*43 for _ in range(200)]
    for p in (14, 19, 2):
        for i in range(600):
            r = [0]*43
            r[10:13] = [i, (p << 8) | 12, p]
            r[19:22] = np.array([.45, 1, .45 if i or p == 14 else 0], '<f4').view('<u4')
            r[38:40] = [0x6000012+p, 12]
            r[42] = p if i or p == 14 else data[-1][42]
            data.append(r)
    return data


@unittest.skipIf(np is None, 'TV comparison requires NumPy')
class Schedule(unittest.TestCase):
    def test_transition(self):
        room, town = trace(), trace()
        expected = (14, 19, 2)
        check_pair(room, town, expected, True)
        # A stale sound bank, stalled picture, extra mute or dropped frame must fail.
        for t, field in [(800, 38), (801, 42), (801, 21), (999, 10), (1000, 40), (1400, 12)]:
            with self.subTest(t=t, field=field):
                old = town[t][field]
                town[t][field] = room[t-1][field] if field != 40 else 256
                with self.assertRaises(ValueError):
                    check_pair(room, town, expected, True)
                town[t][field] = old

    def test_channel_13(self):
        room, town = trace(), trace()
        for row in room[200:]+town[200:]:
            row[11] += 1
            row[39] = 13
        with self.assertRaises(ValueError):
            check_pair(room, town, (14, 19, 2), True)
        check_pair(room, town, (14, 19, 2), True, channel=13)
        town[300][39] = 12
        with self.assertRaises(ValueError):
            check_pair(room, town, (14, 19, 2), True, channel=13)

    def test_weather_cycle(self):
        with self.assertRaises(ValueError):
            forecast([])
        rows = [[0]*46 for _ in range(200)]
        # SoundTv255Weather advances the report on 599, before texture wrap.
        for i in range(1803):
            row = [0]*46
            row[1] = 3000+i
            row[10:12] = [i % 601, 0xff0c]
            day = sum(i >= change for change in (599, 1200, 1801))
            row[44:46] = [((day % 3) << 24) + (2 << 16) + (day << 8), 3]
            rows.append(row)
        self.assertEqual(forecast(rows), (100, 2))
        for tick, field, mask in ((0, 44, 1 << 16), (599, 44, 1 << 24),
                                  (600, 45, 1), (601, 10, 1), (1201, 44, 1 << 8)):
            with self.subTest(tick=tick, field=field):
                rows[200+tick][field] ^= mask
                with self.assertRaises(ValueError):
                    forecast(rows)
                rows[200+tick][field] ^= mask

    def test_music_and_report_advance_independently(self):
        rows = []
        for frame in range(9000):
            r = [0]*46
            r[10] = frame % 601
            report = ((frame+2)//601) % 3
            song = 0 if frame < 4205 else 2 if frame < 8412 else 1
            day = ((frame+2) % 4207)//601
            r[44:46] = [(report << 24) | (song << 16) | (day << 8), 3]
            rows.append(r)
        self.assertEqual(song_changes(rows), [(0, 0), (4205, 2), (8412, 1)])
        for frame, mask in [(4204, 2 << 16), (4205, 2 << 16), (4205, 1 << 24),
                            (4206, 1 << 8), (8412, 3 << 16), (8412, 2 << 16)]:
            with self.subTest(frame=frame, mask=mask):
                rows[frame][44] ^= mask
                with self.assertRaises(ValueError):
                    song_changes(rows)
                rows[frame][44] ^= mask
