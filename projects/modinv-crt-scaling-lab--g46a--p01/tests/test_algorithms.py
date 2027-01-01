import random
import unittest

from src.algorithms import (
    crt_combine,
    modinv_binary_egcd,
    modinv_ext_gcd,
    modinv_fermat_prime,
    modinv_montgomery_batch,
)


class TestModInvCRT(unittest.TestCase):
    def test_inverses_match_builtin(self) -> None:
        p = (1 << 128) - 159
        rng = random.Random(4601)
        vals = [rng.randrange(2, p - 1) for _ in range(32)]
        batch = modinv_montgomery_batch(vals, p)
        for v, bv in zip(vals, batch):
            exp = pow(v, -1, p)
            self.assertEqual(modinv_ext_gcd(v, p), exp)
            self.assertEqual(modinv_binary_egcd(v, p), exp)
            self.assertEqual(modinv_fermat_prime(v, p), exp)
            self.assertEqual(bv, exp)
            self.assertEqual((v * bv) % p, 1)

    def test_crt_and_errors(self) -> None:
        x, mod = crt_combine([2, 3, 2], [3, 5, 7])
        self.assertEqual((x, mod), (23, 105))
        with self.assertRaises(ValueError):
            modinv_ext_gcd(6, 9)
        with self.assertRaises(ValueError):
            modinv_montgomery_batch([3, 0, 5], 11)


if __name__ == "__main__":
    unittest.main()
