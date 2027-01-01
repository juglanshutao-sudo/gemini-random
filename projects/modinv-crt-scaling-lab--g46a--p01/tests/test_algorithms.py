import unittest

from src.algorithms import (
    crt_combine,
    modinv_binary_egcd,
    modinv_ext_gcd,
    modinv_fermat_prime,
    modinv_montgomery_batch,
)


class TestModInvCRT(unittest.TestCase):
    def test_single_and_batch_agreement(self) -> None:
        p = (1 << 61) - 1
        vals = [3, 17, 123456789, p - 2, -37, p + 5]
        batch = modinv_montgomery_batch(vals, p)
        for v, b_inv in zip(vals, batch):
            ref = pow(v, -1, p)
            self.assertEqual(modinv_ext_gcd(v, p), ref)
            self.assertEqual(modinv_binary_egcd(v, p), ref)
            self.assertEqual(modinv_fermat_prime(v, p), ref)
            self.assertEqual(b_inv, ref)
            self.assertEqual((v * ref) % p, 1)

    def test_even_modulus_and_batch_edges(self) -> None:
        self.assertEqual(modinv_binary_egcd(5, 16), 13)
        self.assertEqual(modinv_montgomery_batch([], 17), [])
        self.assertEqual(modinv_montgomery_batch([5], 17), [7])
        with self.assertRaises(ValueError):
            modinv_montgomery_batch([3, 6, 5], 9)

    def test_fermat_rejects_composite_and_invalid_moduli(self) -> None:
        for comp in (9, 15, 561):
            with self.assertRaises(ValueError):
                modinv_fermat_prime(2, comp)
        for bad_m in (1, 0, -5):
            with self.assertRaises(ValueError):
                modinv_ext_gcd(3, bad_m)
        with self.assertRaises(TypeError):
            modinv_ext_gcd(3, True)

    def test_crt_combine_and_validation(self) -> None:
        x, m = crt_combine([2, 3, 2], [3, 5, 7])
        self.assertEqual((x, m), (23, 105))
        with self.assertRaises(ValueError):
            crt_combine([2, 3], [-3, 5])
        with self.assertRaises(ValueError):
            crt_combine([2], [0])
        with self.assertRaises(ValueError):
            crt_combine([1, 2], [4, 6])
        with self.assertRaises(ValueError):
            crt_combine([], [])


if __name__ == "__main__":
    unittest.main()
