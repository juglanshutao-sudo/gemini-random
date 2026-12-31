import unittest
from src.bwt_codec import compress_block, decompress_block, bwt_decode, mtf_encode, mtf_decode, rle_zero_encode, rle_zero_decode


class TestBWTCodec(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        sample = b"banana bandana " * 20
        blob = compress_block(sample)
        self.assertLess(len(blob), len(sample))
        self.assertEqual(decompress_block(blob), sample)
        self.assertEqual(decompress_block(compress_block(b"")), b"")
        with self.assertRaises(ValueError):
            decompress_block(b"BAD!")
        with self.assertRaises(ValueError):
            bwt_decode(b"abc", 99)

    def test_type_and_bool_regressions(self):
        with self.assertRaises(ValueError):
            bwt_decode(b"", False)
        for fn in (mtf_encode, mtf_decode, rle_zero_encode, rle_zero_decode, decompress_block):
            with self.assertRaises(TypeError):
                fn("not-bytes")


if __name__ == "__main__":
    unittest.main()
