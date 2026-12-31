import unittest
from src.range_codec import encode_adaptive, decode_adaptive, shannon_entropy_bits


class TestRangeCodec(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        payload = (b"AAABBBBAAC" * 150) + b"XYZ"
        enc = encode_adaptive(payload)
        self.assertEqual(decode_adaptive(enc), payload)
        self.assertLess(len(enc), len(payload) * 0.45)
        self.assertGreater(shannon_entropy_bits(payload), 1.0)

    def test_empty_and_binary(self):
        self.assertEqual(decode_adaptive(encode_adaptive(b"")), b"")
        raw = bytes(range(256)) * 2
        self.assertEqual(decode_adaptive(encode_adaptive(raw)), raw)
