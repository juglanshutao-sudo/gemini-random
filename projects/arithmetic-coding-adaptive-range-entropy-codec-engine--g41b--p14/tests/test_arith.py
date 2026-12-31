import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from arith_codec import decode_bytes, encode_bytes


class TestArithCodec(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        samples = [
            b"",
            b"a",
            b"\x00",
            b"\xff" * 4000,
            b"aaaaabbbbbcccccdddddaaaaa" * 40,
            bytes(range(256)),
            os.urandom(2048),
        ]
        for data in samples:
            enc = encode_bytes(data)
            self.assertEqual(decode_bytes(enc), data)
        rep = b"aaaaabbbbbcccccdddddaaaaa" * 40
        self.assertLess(len(encode_bytes(rep)), len(rep))

    def test_truncated_and_corrupted_rejected(self):
        with self.assertRaises(ValueError):
            decode_bytes(b"ARC2\x00\x00\x00\x10\x00\x00\x00\x00")
        enc = encode_bytes(b"hello world arithmetic test" * 10)
        with self.assertRaises(ValueError):
            decode_bytes(enc[:-3])
        with self.assertRaises(ValueError):
            decode_bytes(enc, max_output_bytes=5)


if __name__ == "__main__":
    unittest.main()
