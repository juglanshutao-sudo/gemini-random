import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hamming_ecc import decode_bytes_interleaved, decode_hamming84, encode_bytes_interleaved, encode_hamming84


class TestHammingEcc(unittest.TestCase):
    def test_exhaustive_single_bit_correction_and_double_detection(self):
        for nib in range(16):
            cw = encode_hamming84(nib)
            dec, st = decode_hamming84(cw)
            self.assertEqual((dec, st), (nib, "clean"))
            for b in range(8):
                dec1, st1 = decode_hamming84(cw ^ (1 << b))
                self.assertEqual((dec1, st1), (nib, "corrected_single"))
            for b1 in range(8):
                for b2 in range(b1 + 1, 8):
                    _, st2 = decode_hamming84(cw ^ (1 << b1) ^ (1 << b2))
                    self.assertEqual(st2, "detected_double")

    def test_interleaving_corrects_4bit_contiguous_burst(self):
        msg = b"ECC-BURST-TEST!"
        bits = encode_bytes_interleaved(msg, depth=4)
        # Inject a 4-bit contiguous burst error (impossible for single Hamming codeword, trivial with depth=4 interleaving)
        for pos in range(10, 14):
            bits[pos] ^= 1
        decoded, corr, dbl = decode_bytes_interleaved(bits, len(msg), depth=4)
        self.assertEqual(decoded, msg)
        self.assertEqual(corr, 4)
        self.assertEqual(dbl, 0)


if __name__ == "__main__":
    unittest.main()
