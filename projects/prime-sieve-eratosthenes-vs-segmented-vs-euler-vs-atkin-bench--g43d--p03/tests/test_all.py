import unittest
from src.algorithms import SIEVES, sieve_segmented, sieve_eratosthenes


class TestPrimeSieves(unittest.TestCase):
    def test_known_prime_counts_and_square_boundaries(self):
        expected = {0: 0, 1: 0, 2: 1, 3: 2, 4: 2, 5: 3, 24: 9, 25: 9, 49: 15, 100: 25, 121: 30, 169: 39, 1000: 168, 10000: 1229}
        for n, cnt in expected.items():
            ref = None
            for name, fn in SIEVES.items():
                primes, _ = fn(n)
                self.assertEqual(len(primes), cnt, f"{name} wrong count at {n}")
                if ref is None:
                    ref = primes
                else:
                    self.assertEqual(primes, ref, f"{name} prime list mismatch at {n}")

    def test_multi_segment_boundaries(self):
        ref, _ = sieve_eratosthenes(40000)
        got, _ = sieve_segmented(40000, segment_size=32768)
        self.assertEqual(got, ref)
        ref200, _ = sieve_eratosthenes(200)
        for seg in (1, 2, 3, 7, 16):
            self.assertEqual(sieve_segmented(200, segment_size=seg)[0], ref200)

    def test_validation(self):
        for fn in SIEVES.values():
            with self.assertRaises(TypeError):
                fn(True)
            with self.assertRaises(ValueError):
                fn(-5)
        with self.assertRaises(ValueError):
            sieve_segmented(100, segment_size=0)
        with self.assertRaises(ValueError):
            sieve_segmented(100, segment_size=-10)
        with self.assertRaises(TypeError):
            sieve_segmented(100, segment_size=True)


if __name__ == "__main__":
    unittest.main()
