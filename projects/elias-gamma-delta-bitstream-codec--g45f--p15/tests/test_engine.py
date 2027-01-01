import random
import unittest
from src.engine import (
    decode_elias_delta,
    decode_elias_gamma,
    decode_golomb_rice,
    encode_elias_delta,
    encode_elias_gamma,
    encode_golomb_rice,
)


class TestUniversalCodecs(unittest.TestCase):
    def test_round_trips(self):
        vals = [1, 2, 3, 4, 7, 8, 15, 16, 100, 65535, 10**6]
        g_bytes, g_bits = encode_elias_gamma(vals)
        self.assertEqual(decode_elias_gamma(g_bytes, g_bits), vals)
        d_bytes, d_bits = encode_elias_delta(vals)
        self.assertEqual(decode_elias_delta(d_bytes, d_bits), vals)
        # Elias Delta beats Gamma on large integers
        self.assertLess(d_bits, g_bits)

        nonneg = [0, 1, 2, 5, 17, 64, 255]
        for k in (0, 2, 4):
            r_bytes, r_bits = encode_golomb_rice(nonneg, k)
            self.assertEqual(decode_golomb_rice(r_bytes, r_bits, k), nonneg)

    def test_truncated_and_invalid(self):
        g_bytes, g_bits = encode_elias_gamma([1024])
        with self.assertRaises(EOFError):
            decode_elias_gamma(g_bytes, g_bits - 1)
        with self.assertRaises(ValueError):
            encode_elias_gamma([0])
        with self.assertRaises(ValueError):
            encode_golomb_rice([-1], 2)


if __name__ == "__main__":
    unittest.main()


class TestEliasV2Regressions(unittest.TestCase):
    def test_negative_width_and_bool_rejected(self) -> None:
        from src.engine import BitWriter, BitReader
        w = BitWriter()
        with self.assertRaises(ValueError):
            w.write_bits(1, -1)
        r = BitReader(b"\xff", 8)
        with self.assertRaises(ValueError):
            r.read_bits(-1)
        with self.assertRaises(TypeError):
            encode_elias_gamma([True])
