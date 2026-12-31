import unittest
from src.rlp_codec import RLPDecodeError, decode, decode_int, encode

class TestRLPCodec(unittest.TestCase):
    def test_yellowpaper_vectors(self):
        self.assertEqual(encode(b"dog"), b"\x83dog")
        self.assertEqual(encode(memoryview(b"dog")), b"\x83dog")
        self.assertEqual(decode(memoryview(b"\x83dog")), b"dog")
        self.assertEqual(type(decode(bytearray(b"\x83dog"))), bytes)
        self.assertEqual(encode([b"cat", b"dog"]), b"\xc8\x83cat\x83dog")
        self.assertEqual(encode(0), b"\x80")
        self.assertEqual(encode(1024), b"\x82\x04\x00")
        nested = [[], [[]], [[], [[]]]]
        self.assertEqual(decode(encode(nested)), nested)

    def test_strict_canonical_and_type_rejections(self):
        with self.assertRaises(RLPDecodeError): decode(b"\x81\x05")
        with self.assertRaises(RLPDecodeError): decode(b"\xb8\x02ab")
        with self.assertRaises(RLPDecodeError): decode(b"\x80\x00")
        with self.assertRaises(RLPDecodeError): decode_int(b"\x00\x01")
        with self.assertRaises(TypeError): decode("abc")

if __name__ == "__main__":
    unittest.main()
