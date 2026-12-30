import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from entropy_coding import (
    build_canonical_huffman_codes,
    huffman_encode,
    huffman_decode,
    rans_encode,
    rans_decode,
    tans_encode,
    tans_decode,
    benchmark_coders,
)


class TestEntropyCoding(unittest.TestCase):
    def test_canonical_huffman_ordering(self):
        codes = build_canonical_huffman_codes(b"AAAABBBCCD")
        # Lengths: A(65)=1, B(66)=2, C(67)=3, D(68)=3 -> canonical: A='0', B='10', C='110', D='111'
        self.assertEqual(codes[65], "0")
        self.assertEqual(codes[66], "10")
        self.assertEqual(codes[67], "110")
        self.assertEqual(codes[68], "111")

    def test_rans_and_tans_beat_huffman_on_skewed_source(self):
        data = b"A" * 1800 + b"B" * 150 + b"C" * 50
        res = benchmark_coders(data)
        self.assertLess(res["rans_bps"], res["huffman_bps"])
        self.assertLess(res["tans_bps"], res["huffman_bps"])
        self.assertLess(res["tans_bps"] - res["shannon_bps"], 0.05)

    def test_scale_bits_guard_prevents_infinite_loop(self):
        with self.assertRaises(ValueError):
            rans_encode(b"ABCD", scale_bits=17)
        with self.assertRaises(ValueError):
            rans_encode(bytes(range(20)), scale_bits=4)
        # Single-symbol roundtrip
        st, bits, tbl = tans_encode(b"AAAA", table_log=8)
        self.assertEqual(tans_decode(st, bits, 4, tbl), b"AAAA")


if __name__ == "__main__":
    unittest.main()
