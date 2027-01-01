import random
import unittest
from src.spmv_algos import CSRMatrix, CSCMatrix, COOMatrix, ELLPACKMatrix


class TestSpMVFormats(unittest.TestCase):
    def test_exact_equivalence(self):
        rng = random.Random(7)
        n = 32
        trips = [(r, c, rng.uniform(-2.0, 2.0)) for r in range(n) for c in rng.sample(range(n), 5)]
        x = [rng.uniform(-1.0, 1.0) for _ in range(n)]
        y_coo = COOMatrix(n, n, trips).spmv(x)
        for cls in (CSRMatrix, CSCMatrix, ELLPACKMatrix):
            y = cls(n, n, trips).spmv(x)
            for i in range(n):
                self.assertAlmostEqual(y[i], y_coo[i], places=10)

    def test_v2_bounds_and_duplicate_coalescing(self):
        for cls in (COOMatrix, CSRMatrix, CSCMatrix, ELLPACKMatrix):
            with self.assertRaises(IndexError):
                cls(3, 3, [(-1, 0, 1.0)])
            with self.assertRaises(TypeError):
                cls(True, 3, [])
        dup = [(0, 0, 1.0), (0, 0, 2.0), (0, 0, 3.0), (1, 1, 4.0)]
        ell = ELLPACKMatrix(2, 2, dup)
        self.assertEqual(ell.k_max, 1)
        self.assertEqual(ell.spmv([10.0, 20.0]), [60.0, 80.0])


if __name__ == "__main__":
    unittest.main()
