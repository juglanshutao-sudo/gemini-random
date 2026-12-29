import unittest
from codec_lab import huffman_encode, huffman_decode, lz77_encode, lz77_decode, lzw_encode, lzw_decode, mtf_encode, mtf_decode


class TestCodecLab(unittest.TestCase):
    def test_all_codecs_lossless_roundtrip(self):
        samples = [b"AAAAABBBBBCCCCC", b'{"k":1,"v":"abc"}\n' * 10, bytes(range(64))]
        for s in samples:
            enc, codes, _ = huffman_encode(s)
            self.assertEqual(huffman_decode(enc, codes, len(s)), s)
            toks, _ = lz77_encode(s)
            self.assertEqual(lz77_decode(toks), s)
            lzw_c, _ = lzw_encode(s)
            self.assertEqual(lzw_decode(lzw_c), s)
            self.assertEqual(mtf_decode(mtf_encode(s)), s)


if __name__ == "__main__":
    unittest.main()
