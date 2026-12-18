"""Regression tests for title substitution and caption measurements."""
import unittest

from compare_locale import question, verify_field


class LocaleTest(unittest.TestCase):
    def test_agreement_and_title(self):
        code = '\x0e\x0e\6\x0a\2a\4bc'
        title = '\x0e\0\3\2\2\x0e\x11\3\2\0\x0e\0\3\2\uffff'
        self.assertEqual(question(code+' '+title, 'é', False), 'a é')
        self.assertEqual(question(code+' '+title, 'ü', True), 'bc ü')
        for invalid in ('', title+'\x0e', '\x0e\1\3\2\0'):
            with self.assertRaises(ValueError):
                question(invalid, 'track', False)

    def test_width_and_format(self):
        raw = 'é!'.encode()+b'\0'
        verify_field(raw, 3, 'é!', 19100, 191, 'title')
        for length, text, width in ((3, 'é!', 19101), (2, 'é!', 1), (3, 'e!', 1),
                                    (4, 'é!', 1), (3, 'é!', 0)):
            with self.assertRaises(ValueError):
                verify_field(raw, length, text, width, 191, 'title')
        with self.assertRaises(ValueError):
            verify_field(b'a\nb\nc\nd\ne\0', 9, 'a\nb\nc\nd\ne', 1, 274, 'guide')
