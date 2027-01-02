import unittest
from src.bwt_codec import compress_block, decompress_block


class TestBWTCodec(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        msg = (b"BANANA_BANDANA_PANAMA_CANAL_" * 25) + b"end!"
        comp = compress_block(msg)
        self.assertLess(len(comp), len(msg) * 0.4)
        self.assertEqual(decompress_block(comp), msg)
        self.assertEqual(decompress_block(compress_block(b"")), b"")


if __name__ == "__main__":
    unittest.main()
