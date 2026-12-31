import unittest
from src.arith_codec import encode_bytes, decode_bytes


class TestArithCodec(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        sample = b"aaaaabbbbcccdde" * 30
        blob = encode_bytes(sample)
        self.assertLess(len(blob), len(sample))
        self.assertEqual(decode_bytes(blob), sample)
        self.assertEqual(decode_bytes(encode_bytes(b"")), b"")


if __name__ == "__main__":
    unittest.main()
