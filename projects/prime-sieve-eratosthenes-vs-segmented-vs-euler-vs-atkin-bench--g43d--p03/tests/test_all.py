import unittest
from src.algorithms import SIEVES


class TestPrimeSieves(unittest.TestCase):
    def test_known_prime_counts(self):
        # Exact pi(N): pi(10)=4, pi(100)=25, pi(1000)=168, pi(10000)=1229
        expected = {0: 0, 1: 0, 2: 1, 3: 2, 10: 4, 100: 25, 1000: 168, 10000: 1229}
        for n, cnt in expected.items():
            ref = None
            for name, fn in SIEVES.items():
                primes, _ = fn(n)
                self.assertEqual(len(primes), cnt, f"{name} wrong count at {n}")
                if ref is None:
                    ref = primes
                else:
                    self.assertEqual(primes, ref, f"{name} prime list mismatch at {n}")

    def test_validation(self):
        for fn in SIEVES.values():
            with self.assertRaises(TypeError):
                fn(True)
            with self.assertRaises(ValueError):
                fn(-5)


if __name__ == "__main__":
    unittest.main()
