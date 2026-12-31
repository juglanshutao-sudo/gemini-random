import unittest
import numpy as np
from src.matmul_engines import ENGINES


class TestMatmul(unittest.TestCase):
    def test_exact_match_pow2_and_odd(self):
        rng = np.random.default_rng(7)
        for n in (16, 37, 64):
            A = rng.standard_normal((n, n))
            B = rng.standard_normal((n, n))
            ref = A @ B
            for name, fn in ENGINES.items():
                C = fn(A, B)
                self.assertEqual(C.shape, ref.shape)
                self.assertLess(float(np.linalg.norm(C - ref) / np.linalg.norm(ref)), 1e-11, name)


if __name__ == "__main__":
    unittest.main()
