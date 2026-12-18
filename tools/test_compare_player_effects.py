"""Reject truncated and plausible-but-wrong music captures."""
import tempfile
import unittest
from pathlib import Path

from compare_display import ROW
from compare_player_effects import load, record_noise, transfer


class PlayerEffectsTests(unittest.TestCase):
    def test_record_banks(self):
        self.assertEqual(record_noise(249), 0)
        self.assertEqual(record_noise(242), 0x1000867)
        self.assertEqual(record_noise(252), 0x1000868)
        self.assertEqual(record_noise(258), 0x1000869)

    def test_bad_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.bin'
            path.write_bytes(ROW.pack(*([0]*16)))
            with self.assertRaises(ValueError):
                list(load(path, [0], 2))
            with self.assertRaises(ValueError):
                list(load(path, [0x2c46], 1))

    def test_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            files = []
            for number, (source, target) in enumerate(((242, 249), (249, 258), (242, 258), (242, 252))):
                ids = {242: 0x2c46, 249: 0x2a5e, 258: 0x2cfe, 252: 0x2adb}
                path = Path(directory) / str(number)
                files.append(path)
                with path.open('wb') as stream:
                    for tick in range(1800):
                        kind = source if tick < 921 else target
                        row = [0]*16
                        row[1] = tick
                        row[2] = ids[source if tick < 1461 else target]
                        if 596 <= tick < 1461:
                            row[5], row[7], row[9] = 7, 123, kind << 16
                            row[10] = record_noise(kind)
                            if row[10]:
                                slot = 11 if tick < 921 else 12
                                row[slot], row[slot+2] = 456, row[10]
                        stream.write(ROW.pack(*row))
            transfer(files)
            data = bytearray(files[-1].read_bytes())
            for col in (5, 7, 9, 10, 12, 14):
                with self.subTest(column=col):
                    corrupt = data.copy()
                    pos = 921*ROW.size + col*4
                    corrupt[pos:pos+4] = bytes(4)
                    files[-1].write_bytes(corrupt)
                    with self.assertRaises(ValueError):
                        transfer(files)
