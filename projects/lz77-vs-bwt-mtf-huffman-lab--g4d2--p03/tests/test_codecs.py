import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from compress_codecs import (
    compress_lz77_huff, decompress_lz77_huff,
    compress_bwt_mtf_huff, decompress_bwt_mtf_huff,
    compress_adaptive_arith, decompress_adaptive_arith,
)


class TestCodecs(unittest.TestCase):
    def test_roundtrip_all_pipelines(self):
        samples = [
            b"AAAAAAABBBBBBBCCCCCCC",
            b"the quick brown fox jumps over the lazy dog " * 8,
            bytes(range(256)),
        ]
        for s in samples:
            self.assertEqual(decompress_lz77_huff(compress_lz77_huff(s)), s)
            self.assertEqual(decompress_bwt_mtf_huff(compress_bwt_mtf_huff(s)), s)
            self.assertEqual(decompress_adaptive_arith(compress_adaptive_arith(s)), s)


if __name__ == "__main__":
    unittest.main()
