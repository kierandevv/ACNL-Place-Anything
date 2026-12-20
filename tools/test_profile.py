"""Synthetic placement probes only. No executable data is distributed."""
import unittest
import struct
import re
from pathlib import Path
import verify


class ProfileTests(unittest.TestCase):
    def test_optional_pool(self):
        for address in (0x82D144, 0x82D16C, 0x82D148):
            code = list(verify.BITMAP_WORDS)

            def words(site, count=1):
                if site == 0x8F90B0:
                    return (address,)
                self.assertEqual(site, address)
                return tuple(code[:count])

            self.assertEqual(verify.bitmap_method(words, False), address if address == 0x82D144 else 0)
            self.assertEqual(verify.bitmap_method(words, True), address if address != 0x82D148 else 0)
            for i in range(len(code)):
                code[i] ^= 1
                self.assertEqual(verify.bitmap_method(words, True), 0)
                code[i] ^= 1

    def test_original_cartridge_call(self):
        # New 3DS EUR 00086400, shifts 0/40/40, observed on two boots.
        self.assertEqual(verify.translate(0x58CEFC, 0xEB049E25, 0, 40),
                         (0x58CEFC, 0xEB049E2F))

    def test_relations(self):
        self.assertEqual(verify.translate(0x611e84, 0xeb034acf, 0, 40),
                         (0x611e84, 0xeb034ad9))
        self.assertEqual(verify.translate(0x6e5218, 0xebf04869, 0, 40),
                         (0x6e5240, 0xebf0485f))
        self.assertEqual(verify.translate(0x928590, 0x727446, 0, 40),
                         (0x928590, 0x727446))

    def test_addresses_and_guards(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / 'plugin/Outdoor.cpp').read_text()
        guards = {int(a, 16): int(b, 16) for a, b in
                  re.findall(r'guard\((0x\w+),(0x\w+)\)', source)}
        for a, b in guards.items():
            self.assertEqual(verify.profile_words().get(a), b, hex(a))
        files = list((root / 'plugin').glob('*.inc')) + [root / 'tools/comparison/benchmark.inc']
        source += ''.join(p.read_text() for p in files)
        palette = {int(a, 16): int(b, 16) for a, b in
                   re.findall(r'paletteWord\((0x\w+),(0x\w+)\)', source)}
        self.assertEqual(palette, {**verify.PALETTE_WORDS, **verify.CLOCK_WORDS, **verify.TERRAIN_WORDS})
        guards.update(palette)
        for addr in re.findall(r'gameSite\((0x\w+)\)', source):
            self.assertIn(int(addr, 16), guards, addr)
        for addr in re.findall(r'(?:reinterpret_cast<[^;\n]*?>|Hook.Initialize)\((0x[0-9A-Fa-f]{6})[),]', source):
            self.assertFalse(0x6b09f0 < int(addr, 16) < 0x83a000, addr)

    def test_stereo_pose_checks(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / 'plugin/Services.inc').read_text()
        pose = source.split('bool stereoPose(', 1)[1].split('void stopStereo(', 1)[0]
        checks = re.findall(r'matches\((0x\w+),(0x\w+)\)', pose)
        self.assertEqual(len(checks), 27)
        for addr, value in checks:
            self.assertEqual(verify.profile_words().get(int(addr, 16)), int(value, 16), addr)

    def test_unique_mappings(self):
        words = verify.profile_words()
        for audio, stats in ((0, 0), (0, 40), (40, 40)):
            mapped = dict(verify.translate(k, v, audio, stats) for k, v in words.items())
            self.assertEqual(len(mapped), len(words))

    def test_original_candidate(self):
        # Structural fixture only. A successful probe does not identify a ROM.
        for audio, stats in ((0, 0), (0, 40), (40, 40)):
            data = bytearray(0x890000)

            def put(address, *values):
                struct.pack_into(f'<{len(values)}I', data, address-0x100000, *values)

            for k, v in verify.profile_words().items():
                put(*verify.translate(k, v, audio, stats))
            put(0x6B40F0, 0xE3A00001)  # Physical cartridge, second log.
            put(0x88A508, 2, 0x88B3F0, 0, 0x88B400, 0)
            put(0x88B3F0, 0x10002, 0x95A8F4, 0xF0000, 0xAC2888)
            for i, cells in enumerate((1, 2, 4, 6, 9)):
                put(0x952A08+4*i, 0x200000+32*i)
                put(0x200010+32*i, cells)
            put(0x846E3C, 2944)
            put(0x88919C, 38, 0, 0, 48)
            self.assertIn(f'{audio}/{stats}/40', verify.verify(data, original=True))
            self.assertIn('fallback lamp colour', verify.verify(data, original=True))
            for k, v in verify.PALETTE_WORDS.items():
                put(*verify.translate(k, v, audio, stats))
            self.assertIn('native lamp palette', verify.verify(data, original=True))
            self.assertNotIn('daylight ceiling', verify.verify(data, original=True))
            for k, v in verify.CLOCK_WORDS.items():
                put(k, v)
            self.assertIn('daylight ceiling', verify.verify(data, original=True))
            self.assertNotIn('terrain lighting', verify.verify(data, original=True))
            for k, v in verify.TERRAIN_WORDS.items():
                put(k, v)
            self.assertIn('terrain lighting', verify.verify(data, original=True))
            put(0x58CEFC, 0xEB049E25)
            with self.assertRaisesRegex(ValueError, '0x58cefc'):
                verify.verify(data, original=True)
            put(0x58CEFC, 0xEB049E2F)
            put(0x6B4118, 0xE3A00001)
            with self.assertRaisesRegex(ValueError, '0x6b4118'):
                verify.verify(data, original=True)
            put(0x6B4118, 0xE5954010)
            with self.assertRaises(ValueError):
                verify.verify(data)
            put(0x6E5240, 0)
            with self.assertRaisesRegex(ValueError, '0x6e5240'):
                verify.verify(data, original=True)
            put(0x6B8478+40-stats, 0xE92D4070, 0xE1A04000)
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                verify.verify(data, original=True)
