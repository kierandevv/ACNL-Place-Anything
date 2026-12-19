import struct
import unittest

from check_minigames import check_claim, check_gifts, check_replay, check_score, check_story, checksum, compare, compare_puzzle, new_attachments, records
from check_recovery import crc32c


def fixture(*offsets):
    data = bytearray(0x89b00)
    for offset, size in ((0, 0x6b84), (0x6b88, 0x38f4)):
        crc = crc32c(bytes(size))
        for player in range(4):
            struct.pack_into('<I', data, 0xa0 + player * 0xa480 + offset, crc)
    data[0x50340] = 4
    for offset in offsets:
        data[0x5033c+offset] = 1
    struct.pack_into('<I', data, 0x5033c, checksum(data[0x50340:0x52c30]))
    struct.pack_into('<I', data, 0x52c30, checksum(data[0x52c34:0x53424]))
    return data


class MinigameTest(unittest.TestCase):
    def test_checksum(self):
        self.assertEqual(checksum(b'123456789'), 0x765e7680)
        bad = fixture()
        bad[0x52c2f] ^= 1
        with self.assertRaisesRegex(ValueError, "minigame block"):
            records(bad)

    def test_last_resident(self):
        after = fixture(0x47, 0x27a7, 0x27cb, 0x28a3, 0x28b3, 0x28c3, 0x28d3, 0x28e3, 0x28f3)
        self.assertEqual(compare(fixture(), after, 4), 9)

    def test_unexpected_changes(self):
        before = fixture()
        with self.assertRaisesRegex(ValueError, "No minigame"):
            compare(before, before)
        with self.assertRaisesRegex(ValueError, "Another resident"):
            compare(before, fixture(0x48, 0x28b0))

    def test_separate_puzzle_block(self):
        before = fixture()
        after = fixture(0x28f8)
        self.assertEqual(compare_puzzle(before, after), 1)
        with self.assertRaisesRegex(ValueError, "Puzzle League data"):
            compare(before, after)
        after[0x53423] ^= 1
        with self.assertRaisesRegex(ValueError, "Puzzle League checksum"):
            compare_puzzle(before, after)

    def test_coupon_collection(self):
        def balance(wallet, pending, puzzle=0):
            data = fixture()
            for slot, value in enumerate((wallet, 0, 0, 0, pending, puzzle)):
                word = (0x8f187432 + value).to_bytes(4, 'little')
                struct.pack_into('<4sHBB', data, 0x8dbc+8*slot, word, 0, 28, (sum(word)+0xba) & 255)
            struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0xa520]))
            return data

        before, after = balance(14, 2), balance(16, 0)
        self.assertEqual(check_claim(before, after), 2)
        self.assertEqual(check_claim(before, after, bonus='island'), 2)
        self.assertEqual(check_claim(balance(14, 0, 1), balance(15, 0), bonus='puzzle'), 1)
        for source, saved in [('puzzle', before), ('island', balance(14, 0, 2)),
                              ('puzzle', balance(14, 1, 1))]:
            with self.assertRaisesRegex(ValueError, 'selected minigame'):
                check_claim(saved, after, bonus=source)
        for wrong in (before, balance(16, 2), balance(18, 0)):
            with self.assertRaisesRegex(ValueError, 'pending'):
                check_claim(before, wrong)
        with self.assertRaisesRegex(ValueError, 'pending'):
            check_claim(after, after)

    def test_story_keeps_score(self):
        def story(stage, other, score):
            data = fixture()
            struct.pack_into('<II', data, 0x52c34, stage, other)
            struct.pack_into('<I', data, 0x52c9c, score)
            struct.pack_into('<I', data, 0x52c30, checksum(data[0x52c34:0x53424]))
            return data

        old = story(2, 2, 3270)
        self.assertEqual(check_story(old, story(4, 4, 3270)), (2, 4, 3270, 2))
        self.assertEqual(check_story(story(6, 6, 3270), story(0, 7, 3270)), (6, 7, 3270, 2))
        for invalid in (story(3, 2, 3270), story(1, 1, 3270), story(4, 4, 0),
                        story(0, 6, 3270), story(7, 7, 3270), story(8, 8, 3270)):
            with self.assertRaises(ValueError):
                check_story(old, invalid)

    def test_replay_keeps_prior_clear_and_scores(self):
        def replay(stage, best=7, second=8866):
            data = fixture()
            struct.pack_into('<II', data, 0x52c34, stage, best)
            struct.pack_into('<III', data, 0x52c9c, 16941, 0, second)
            struct.pack_into('<I', data, 0x52c30, checksum(data[0x52c34:0x53424]))
            return data

        self.assertEqual(check_replay(replay(0), replay(1)), (0, 1))
        for invalid in (replay(0), replay(2, best=2), replay(3), replay(2, second=0)):
            with self.assertRaises(ValueError):
                check_replay(replay(1), invalid)

    def test_easy_leaderboard_shift(self):
        def result(*scores, stage=7):
            data = fixture()
            struct.pack_into('<I', data, 0x52c38, stage)
            for i, score in enumerate(scores):
                struct.pack_into('<II', data, 0x52c9c+8*i, score, i*11)
            struct.pack_into('<I', data, 0x52c30, checksum(data[0x52c34:0x53424]))
            return data

        before = result(3270)
        self.assertEqual(check_score(before, result(8866, 3270)), (3270, 8866))
        for invalid in (result(3270, 3270), result(8866), result(8866, 3270, stage=6),
                        result(8866, 3270, 4300), result(8866, 3270, 0, 0, 1)):
            with self.assertRaises(ValueError):
                check_score(before, invalid)

    def test_mail_counts_ignore_reordering(self):
        def mail(*items):
            data = bytearray(0x89b00)
            for i in range(10):
                item = items[i] if i < len(items) else 0x7ffe
                struct.pack_into('<H', data, 0x73958+i*0x280+0x274, item)
            struct.pack_into('<I', data, 0x73954, crc32c(data[0x73958:0x89ae0]))
            return data

        old, new = mail(0x3018, 0x23e7), mail(0x23e7, 0x3018, 0x3018)
        self.assertEqual(new_attachments(old, new)['mailbox'], {0x3018: 1})
        self.assertEqual(new_attachments(old, new, 2)['mailbox'], {})
        new[0x7bdf8] ^= 1
        with self.assertRaisesRegex(ValueError, 'storage checksum'):
            new_attachments(old, new)

    def test_puzzle_gifts(self):
        def gifts(mail=(), pockets=(), carried=()):
            data = fixture()
            for start, items in ((0x73958, mail), (0x70a8, carried)):
                for slot, item in enumerate(items):
                    struct.pack_into('<H', data, start+slot*0x280+0x274, item)
            for slot, item in enumerate(pockets):
                struct.pack_into('<I', data, 0x6c70+slot*4, item)
            struct.pack_into('<I', data, 0x6c28, crc32c(data[0x6c2c:0xa520]))
            struct.pack_into('<I', data, 0x73954, crc32c(data[0x73958:0x89ae0]))
            return data

        prizes = (0x248f, 0x23e7)
        before = gifts(mail=prizes)
        check_gifts(before, gifts(pockets=prizes[::-1]))
        for invalid in (gifts(pockets=prizes[:1]), gifts(pockets=prizes*2),
                        gifts(prizes, prizes), gifts((), prizes, prizes)):
            with self.assertRaisesRegex(ValueError, 'mailbox gift'):
                check_gifts(before, invalid)
