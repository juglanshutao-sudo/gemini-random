import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rowaction import block_kaczmarz, cimmino_solve, cyclic_kaczmarz, randomized_kaczmarz


class TestRowAction(unittest.TestCase):
    def test_solvers_converge_on_well_conditioned(self):
        rng = np.random.default_rng(7)
        A = rng.standard_normal((60, 15))
        x_true = rng.standard_normal(15)
        b = A @ x_true
        for fn in [
            lambda: cyclic_kaczmarz(A, b, 1e-5, 100),
            lambda: randomized_kaczmarz(A, b, 1e-5, 100, seed=1),
            lambda: block_kaczmarz(A, b, 6, 1e-5, 100, seed=1),
            lambda: cimmino_solve(A, b, None, 1e-5, 200),
        ]:
            xh, _, _, ok = fn()
            self.assertTrue(ok)
            self.assertLess(np.linalg.norm(xh - x_true) / np.linalg.norm(x_true), 1e-4)

    def test_zero_matrix_and_partial_block_and_near_zero_row(self):
        A_zero = np.zeros((6, 3))
        b_zero = np.ones(6)
        _, sw, _, ok = randomized_kaczmarz(A_zero, b_zero)
        self.assertFalse(ok)
        self.assertEqual(sw, 0)

        # Partial block: m=10, block_size=6 (remainder 4 rows must not be dropped)
        rng = np.random.default_rng(12)
        A10 = rng.standard_normal((10, 4))
        x10 = np.array([1.0, 2.0, -1.0, 0.5])
        xh, _, _, ok = block_kaczmarz(A10, A10 @ x10, block_size=6, tol=1e-6, max_sweeps=80, seed=0)
        self.assertTrue(ok)
        self.assertLess(np.linalg.norm(xh - x10), 1e-4)

        # Cimmino near-zero inconsistent row must be masked out cleanly
        A_nz = np.array([[1.0, 0.0], [0.0, 1.0], [1e-18, 0.0]])
        b_nz = np.array([1.0, 2.0, 100.0])
        xc, _, _, _ = cimmino_solve(A_nz, b_nz, tol=1e-6, max_sweeps=50)
        self.assertAlmostEqual(xc[0], 1.0, places=4)
        self.assertAlmostEqual(xc[1], 2.0, places=4)


if __name__ == "__main__":
    unittest.main()
