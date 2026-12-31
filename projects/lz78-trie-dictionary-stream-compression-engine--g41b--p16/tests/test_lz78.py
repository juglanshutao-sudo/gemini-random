import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from lz78 import compress, decompress


class TestLZ78(unittest.TestCase):
    def test_roundtrip_and_trailing_match(self):
        for data in (b"", b"x", b"xx", b"abababab", b"ABRACADABRA" * 60, os.urandom(4096)):
            c = compress(data)
            self.assertEqual(decompress(c), data)
        rep = b"ABRACADABRA" * 60
        self.assertLess(len(compress(rep)), len(rep))

    def test_midstream_sentinel_and_malformed_rejected(self):
        # Mid-stream (idx, 256) sentinel must raise ValueError
        bad = b"LZ78\x00\x00\x00\x02\x00\x00\x01\x00\x00\x00\x00A"
        with self.assertRaises(ValueError):
            decompress(bad)
        with self.assertRaises(ValueError):
            decompress(b"BAD!\x00\x00\x00\x00")


if __name__ == "__main__":
    unittest.main()
