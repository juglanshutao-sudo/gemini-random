import unittest
from src.range_codec import encode_adaptive, decode_adaptive, shannon_entropy_bits


class TestRangeCodec(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        payload = (b"AAABBBBAAC" * 150) + b"XYZ"
        enc = encode_adaptive(payload)
        self.assertEqual(decode_adaptive(enc), payload)
        self.assertLess(len(enc), len(payload) * 0.45)
        self.assertEqual(str(shannon_entropy_bits(b"AAAA")), "0.0")

    def test_forged_header_rejected(self):
        with self.assertRaises(ValueError):
            decode_adaptive((10_000_000).to_bytes(4, "big") + b"\x00\x00\x00\x00")
