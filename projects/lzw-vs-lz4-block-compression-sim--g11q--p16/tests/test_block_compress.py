import unittest
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from block_compress import lzw_compress, lzw_decompress, lz4_block_compress, lz4_block_decompress


class TestBlockCompressV2(unittest.TestCase):
    def test_roundtrip_and_short_inputs(self):
        for n in range(0, 20):
            data = bytes((i * 17) % 256 for i in range(n))
            self.assertEqual(lzw_decompress(lzw_compress(data)), data)
            self.assertEqual(lz4_block_decompress(lz4_block_compress(data)), data)

        rep = b"ABCD" * 500 + b"XYZ" * 300
        c_lzw = lzw_compress(rep)
        c_lz4 = lz4_block_compress(rep)
        self.assertEqual(lzw_decompress(c_lzw), rep)
        self.assertEqual(lz4_block_decompress(c_lz4), rep)
        self.assertLess(len(c_lz4), len(rep) * 0.1)

    def test_corrupt_payloads_and_max_codes_guards(self):
        with self.assertRaises(ValueError):
            lzw_compress(b"abc", max_codes=100)
        with self.assertRaises(ValueError):
            lzw_compress(b"abc", max_codes=70000)
        with self.assertRaises(ValueError):
            lzw_decompress(struct.pack(">H", 300))  # Corrupt initial code >= 256
        with self.assertRaises(ValueError):
            lz4_block_decompress(b"\x10a\x00\x00")  # Zero offset
        with self.assertRaises(ValueError):
            lz4_block_decompress(b"\xf0")  # Truncated ext literal len


if __name__ == "__main__":
    unittest.main()
