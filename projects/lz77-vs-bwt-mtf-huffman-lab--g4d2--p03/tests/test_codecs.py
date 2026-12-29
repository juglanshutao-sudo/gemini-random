import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from compress_codecs import (
    lz77_encode, lz77_decode,
    compress_lz77_huff, decompress_lz77_huff,
    compress_bwt_mtf_huff, decompress_bwt_mtf_huff,
    compress_adaptive_arith, decompress_adaptive_arith,
)


class TestCodecsV2(unittest.TestCase):
    def test_roundtrip_edge_cases_and_rescaling(self):
        samples = [
            b"",
            b"x",
            b"\x00" * 500,
            b"the quick brown fox jumps over the lazy dog " * 8,
            bytes(range(256)),
            b"AB" * 9000,  # > 16384 triggers adaptive arithmetic rescaling
        ]
        for s in samples:
            self.assertEqual(decompress_lz77_huff(compress_lz77_huff(s)), s)
            self.assertEqual(decompress_bwt_mtf_huff(compress_bwt_mtf_huff(s)), s)
            self.assertEqual(decompress_adaptive_arith(compress_adaptive_arith(s)), s)

    def test_lz77_bounds_validation(self):
        with self.assertRaises(ValueError):
            lz77_encode(b"abcdef", window=70000)
        with self.assertRaises(ValueError):
            lz77_encode(b"abcdef", max_match=300)
        with self.assertRaises(ValueError):
            lz77_decode(bytes([0, 65, 1, 0, 0, 3]))  # dist=0 invalid


if __name__ == "__main__":
    unittest.main()
