import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from universal_codec import (
    elias_gamma_encode, elias_gamma_decode,
    elias_delta_encode, elias_delta_decode,
    fibonacci_encode, fibonacci_decode,
)


class TestUniversalCodec(unittest.TestCase):
    def test_roundtrip_all_three_codecs(self):
        data = [1, 2, 3, 5, 8, 13, 42, 1000, 65537, 10**9]
        for enc, dec in [
            (elias_gamma_encode, elias_gamma_decode),
            (elias_delta_encode, elias_delta_decode),
            (fibonacci_encode, fibonacci_decode),
        ]:
            raw = enc(data)
            self.assertEqual(dec(raw), data)

    def test_invalid_inputs_rejected(self):
        for bad in ([0], [-1], [True]):
            with self.assertRaises(ValueError):
                fibonacci_encode(bad)


if __name__ == "__main__":
    unittest.main()
