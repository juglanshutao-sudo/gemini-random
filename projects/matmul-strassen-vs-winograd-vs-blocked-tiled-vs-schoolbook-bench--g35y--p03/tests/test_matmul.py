import unittest
import numpy as np
from src.matmul_engines import ENGINES


class TestMatmul(unittest.TestCase):
    def test_square_odd_and_nonsquare(self):
        rng = np.random.default_rng(7)
        for shpA, shpB in (((1, 1), (1, 1)), ((16, 16), (16, 16)), ((37, 37), (37, 37)), ((16, 10), (10, 20))):
            A = rng.standard_normal(shpA)
            B = rng.standard_normal(shpB)
            ref = A @ B
            for name, fn in ENGINES.items():
                C = fn(A, B)
                self.assertEqual(C.shape, ref.shape, name)
                self.assertLess(float(np.linalg.norm(C - ref) / max(np.linalg.norm(ref), 1e-15)), 1e-11, name)

    def test_incompatible_shapes_raise(self):
        for fn in ENGINES.values():
            with self.assertRaises(ValueError):
                fn(np.ones((3, 4)), np.ones((5, 3)))


if __name__ == "__main__":
    unittest.main()
