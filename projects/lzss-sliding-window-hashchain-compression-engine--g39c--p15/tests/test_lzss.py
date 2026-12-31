import struct, unittest
from src.lzss import compress, decompress


class TestLZSS(unittest.TestCase):
    def test_roundtrip_and_ratio(self):
        payload = (b"ABCD1234ABCD1234_REPEAT_BLOCK_" * 40) + b"tail!"
        comp = compress(payload)
        self.assertLess(len(comp), len(payload) * 0.35)
        self.assertEqual(decompress(comp), payload)
        self.assertEqual(decompress(compress(b"")), b"")

    def test_r5_validation_and_strict_framing(self):
        with self.assertRaises(ValueError):
            compress(b"abc", max_chain=0)
        with self.assertRaises(ValueError):
            compress(b"abc", max_chain=-1)
        with self.assertRaises(ValueError):
            compress(b"abc", max_chain=True)
        # Non-zero unused flag bits rejected
        with self.assertRaises(ValueError):
            decompress(b"LZSS" + struct.pack("<I", 1) + b"\xfeA")


if __name__ == "__main__":
    unittest.main()
