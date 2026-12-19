import unittest

from check_heap_map import available, BLOCK, HEADER, spans


class HeapMapTests(unittest.TestCase):
    def test_choose_by_raw_size_before_alignment(self):
        # The larger raw range loses more bytes to page alignment.
        blocks = [(339544, 92920), (672720, 93216)]
        self.assertEqual(available(3292, blocks), (89308, 91708))
        self.assertEqual(available(3292, [(58724, 210492)]), (206988, 206988))

    def test_skip_blocks_too_short_for_alignment(self):
        self.assertEqual(available(0, [(152, 100)]), (0, 0))
        self.assertEqual(available(0, [(4080, 4)]), (4, 4))

    def test_reject_bad_snapshot(self):
        head = HEADER.pack(3, 0, 8192, 2, 10, 0)
        data = head + BLOCK.pack(152, 48) + BLOCK.pack(216, 64)
        self.assertEqual(len(list(spans(data))), 1)
        for raw in (data[:-1], data+data, head + BLOCK.pack(152, 64) + BLOCK.pack(216, 64),
                    head + BLOCK.pack(152, 48) + BLOCK.pack(216, 8192)):
            with self.assertRaises(ValueError):
                list(spans(raw))
