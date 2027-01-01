import random
import unittest
from src.spmv_algos import CSRMatrix, CSCMatrix, COOMatrix, ELLPACKMatrix


class TestSpMVFormats(unittest.TestCase):
    def test_exact_equivalence(self):
        rng = random.Random(7)
        n = 32
        trips = []
        for r in range(n):
            for c in rng.sample(range(n), 5):
                trips.append((r, c, rng.uniform(-2.0, 2.0)))
        x = [rng.uniform(-1.0, 1.0) for _ in range(n)]
        y_coo = COOMatrix(n, n, trips).spmv(x)
        y_csr = CSRMatrix(n, n, trips).spmv(x)
        y_csc = CSCMatrix(n, n, trips).spmv(x)
        y_ell = ELLPACKMatrix(n, n, trips).spmv(x)
        for i in range(n):
            self.assertAlmostEqual(y_csr[i], y_coo[i], places=10)
            self.assertAlmostEqual(y_csc[i], y_coo[i], places=10)
            self.assertAlmostEqual(y_ell[i], y_coo[i], places=10)


if __name__ == "__main__":
    unittest.main()
