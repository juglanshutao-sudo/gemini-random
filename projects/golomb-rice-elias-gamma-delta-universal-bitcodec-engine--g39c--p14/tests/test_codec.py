import unittest
from src.universal_codec import (
    elias_gamma_encode, elias_gamma_decode, elias_delta_encode, elias_delta_decode,
    golomb_encode, golomb_decode, rice_encode, rice_decode, pack_bits, unpack_bits,
)


class TestUniversalCodec(unittest.TestCase):
    def test_roundtrip_all_codecs(self):
        for n in [1, 2, 3, 7, 16, 42, 255, 1024]:
            eg = elias_gamma_encode(n)
            self.assertEqual(elias_gamma_decode(eg)[0], n)
            ed = elias_delta_encode(n)
            self.assertEqual(elias_delta_decode(ed)[0], n)
        for m in [1, 2, 3, 5, 7, 8, 12]:
            for n in range(0, 40):
                g = golomb_encode(n, m)
                self.assertEqual(golomb_decode(g, m)[0], n)
        for k in [0, 1, 3, 5]:
            for n in [0, 1, 5, 19, 100]:
                self.assertEqual(rice_decode(rice_encode(n, k), k)[0], n)
        bs = "1011001010111"
        self.assertEqual(unpack_bits(pack_bits(bs)), bs)

    def test_r5_validation_guards(self):
        with self.assertRaises(ValueError):
            elias_gamma_encode(1.5)
        with self.assertRaises(ValueError):
            golomb_encode(True, 3)
        with self.assertRaises(ValueError):
            golomb_decode("0a", 2)
        with self.assertRaises(ValueError):
            elias_gamma_decode("1", pos=-1)
        with self.assertRaises(ValueError):
            pack_bits("0102")


if __name__ == "__main__":
    unittest.main()
