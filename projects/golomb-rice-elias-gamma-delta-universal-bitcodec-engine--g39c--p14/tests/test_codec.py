import unittest
from src.universal_codec import (
    elias_gamma_encode, elias_gamma_decode,
    elias_delta_encode, elias_delta_decode,
    golomb_encode, golomb_decode,
    rice_encode, rice_decode,
    pack_bits, unpack_bits,
)


class TestUniversalCodec(unittest.TestCase):
    def test_roundtrip_all_codes(self):
        vals = [1, 2, 3, 5, 8, 17, 63, 255, 1024]
        for v in vals:
            bg = elias_gamma_encode(v)
            self.assertEqual(elias_gamma_decode(bg), (v, len(bg)))
            bd = elias_delta_encode(v)
            self.assertEqual(elias_delta_decode(bd), (v, len(bd)))
        for m in [1, 3, 5, 8, 10]:
            for v in [0, 1, 2, 7, 15, 42]:
                g = golomb_encode(v, m)
                self.assertEqual(golomb_decode(g, m), (v, len(g)))
        bits = "".join(rice_encode(v, 3) for v in [0, 4, 9, 31, 64])
        packed = pack_bits(bits)
        self.assertEqual(unpack_bits(packed), bits)
