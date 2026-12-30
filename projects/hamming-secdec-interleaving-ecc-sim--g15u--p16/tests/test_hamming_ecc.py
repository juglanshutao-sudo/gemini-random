import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hamming_ecc import encode_hamming84, decode_hamming84, encode_bytes_interleaved, decode_bytes_interleaved


class TestHammingECC(unittest.TestCase):
    def test_exhaustive_single_and_double_bit_errors(self):
        for nib in range(16):
            cw = encode_hamming84(nib)
            dec, st = decode_hamming84(cw)
            self.assertEqual((dec, st), (nib, "ok"))
            for b1 in range(8):
                dec1, st1 = decode_hamming84(cw ^ (1 << b1))
                self.assertEqual((dec1, st1), (nib, "corrected_single"))
            for b1 in range(8):
                for b2 in range(b1 + 1, 8):
                    _, st2 = decode_hamming84(cw ^ (1 << b1) ^ (1 << b2))
                    self.assertEqual(st2, "double_error_detected")

    def test_interleaving_recovers_depth_burst_and_detects_depth_plus_one(self):
        msg = b"GeminiLabECC!"
        bits = encode_bytes_interleaved(msg, depth=4)
        for i in range(10, 14):  # 4-bit burst == depth
            bits[i] ^= 1
        rec, stats = decode_bytes_interleaved(bits, len(msg), depth=4)
        self.assertEqual(rec, msg)
        self.assertEqual(stats["corrected_single"], 4)
        self.assertEqual(stats["double_error_detected"], 0)

        # 5-bit burst == depth + 1 triggers double-error detection
        bits2 = encode_bytes_interleaved(msg, depth=4)
        for i in range(0, 5):
            bits2[i] ^= 1
        _, stats2 = decode_bytes_interleaved(bits2, len(msg), depth=4)
        self.assertGreater(stats2["double_error_detected"], 0)

    def test_input_validation_bounds(self):
        with self.assertRaises(ValueError):
            encode_hamming84(16)
        with self.assertRaises(ValueError):
            decode_hamming84(300)
        with self.assertRaises(ValueError):
            encode_bytes_interleaved(b"ab", depth=0)
        with self.assertRaises(ValueError):
            decode_bytes_interleaved([0, 1, 0], orig_len=1, depth=4)


if __name__ == "__main__":
    unittest.main()
