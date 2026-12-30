import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from entropy_coding import shannon_entropy_bits, huffman_encode, huffman_decode, rans_encode, rans_decode


class TestEntropyCoding(unittest.TestCase):
    def test_rans_beats_huffman_on_skewed_stream(self):
        data = bytes([0] * 9000 + [1] * 1000)
        H = shannon_entropy_bits(data)
        hb, hc, hbits = huffman_encode(data)
        self.assertEqual(huffman_decode(hb, hc, hbits), data)
        st, words, freqs, cum, n = rans_encode(data)
        self.assertEqual(rans_decode(st, words, freqs, cum, n), data)
        rans_bps = (len(words) * 16 + 32) / len(data)
        huff_bps = hbits / len(data)
        self.assertLess(rans_bps, H + 0.03)
        self.assertLess(rans_bps, huff_bps - 0.45)

    def test_multimodal_roundtrip(self):
        data = (b"AAABBC" * 500) + bytes(range(32)) * 20
        hb, hc, hbits = huffman_encode(data)
        self.assertEqual(huffman_decode(hb, hc, hbits), data)
        st, words, freqs, cum, n = rans_encode(data)
        self.assertEqual(rans_decode(st, words, freqs, cum, n), data)


if __name__ == "__main__":
    unittest.main()
