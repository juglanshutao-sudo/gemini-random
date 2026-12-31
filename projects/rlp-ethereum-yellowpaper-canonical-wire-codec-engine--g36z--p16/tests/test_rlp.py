import unittest
from src.rlp_codec import RLPDecodeError, decode, decode_int, encode, encode_int

class TestRLPCodec(unittest.TestCase):
    def test_yellowpaper_vectors(self):
        self.assertEqual(encode(b"dog"), b"\x83dog")
        self.assertEqual(encode([b"cat", b"dog"]), b"\xc8\x83cat\x83dog")
        self.assertEqual(encode(b""), b"\x80")
        self.assertEqual(encode([]), b"\xc0")
        self.assertEqual(encode(0), b"\x80")
        self.assertEqual(encode(1024), b"\x82\x04\x00")
        nested = [[], [[]], [[], [[]]]]
        self.assertEqual(decode(encode(nested)), nested)
        long_s = b"a" * 60
        self.assertEqual(decode(encode(long_s)), long_s)

    def test_strict_canonical_rejections(self):
        with self.assertRaises(RLPDecodeError):
            decode(b"\x81\x05")  # non-canonical single byte < 0x80
        with self.assertRaises(RLPDecodeError):
            decode(b"\xb8\x02ab")  # non-canonical long length for short string
        with self.assertRaises(RLPDecodeError):
            decode(b"\x80\x00")  # trailing byte
        with self.assertRaises(RLPDecodeError):
            decode_int(b"\x00\x01")  # leading zero int

if __name__ == "__main__":
    unittest.main()
