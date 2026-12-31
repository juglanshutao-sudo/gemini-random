import struct, unittest
from src.lzss import compress, decompress, MAGIC


class TestLZSS(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        payload = (b"THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG. " * 40) + bytes(range(64))
        c = compress(payload)
        self.assertLess(len(c), len(payload) * 0.25)
        self.assertEqual(decompress(c), payload)
        # Empty + run-length overlap
        self.assertEqual(decompress(compress(b"")), b"")
        self.assertEqual(decompress(compress(b"A" * 500)), b"A" * 500)

    def test_malformed_protection(self):
        with self.assertRaises(ValueError):
            decompress(MAGIC + struct.pack("<I", 999_999_999), max_output_bytes=1024)
        with self.assertRaises(ValueError):
            decompress(compress(b"hello") + b"\x00")
