import struct
import unittest

from check_stereo_controls import check_button, check_replacements


def xyz(x, y, z):
    return struct.unpack('<III', struct.pack('<fff', x, y, z))


def unchanged_list():
    result = []
    for t in range(800):
        row = [0]*64
        row[1], row[3] = 1600+t, t
        row[5:8], row[33:36] = xyz(1360, 112, 943), xyz(1360, 112, 912)
        row[9], row[32] = 0x8ea4a4, 1
        row[11:13] = (7, 123) if t >= 463 else (1, 0)
        row[61] = int(t < 764)
        row[63] = (15 if t < 764 else 6) << 16
        if 430 <= t < 435:
            row[63] |= 1
        row[63] |= {300: 2, 520: 1024, 740: 4}.get(t, 0)
        result.append(tuple(row))
    return result


class StereoControls(unittest.TestCase):
    def test_l_does_not_change_selection(self):
        check_button(unchanged_list(), 'U', 512)

    def test_reject_input_and_selector_regressions(self):
        for t, field, value in ((520, 63, 15 << 16), (522, 61, 257), (525, 61, 0x3030001),
                                (540, 12, 321), (620, 14, 1), (764, 63, 15 << 16)):
            with self.subTest(update=t, field=field):
                rows = unchanged_list()
                row = list(rows[t])
                row[field] = value
                rows[t] = tuple(row)
                with self.assertRaises(ValueError):
                    check_button(rows, 'U', 512)

    def test_song_replacement_requires_the_whole_load_and_stable_handle(self):
        rows = unchanged_list()
        for t, song in ((544, 2), (644, 0)):
            for tick in range(t-16, 620 if song else 800):
                row = list(rows[tick])
                row[11:15] = (1 if tick < t else 7, 0 if tick < t else t, 0, song)
                rows[tick] = tuple(row)
        check_replacements(rows, 1, 0)
        for t, field, value in ((528, 11, 0), (544, 11, 1), (600, 12, 123), (650, 14, 1)):
            changed = rows.copy()
            row = list(rows[t])
            row[field] = value
            changed[t] = tuple(row)
            with self.assertRaises(ValueError):
                check_replacements(changed, 1, 0)
