import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rowaction import cyclic_kaczmarz, randomized_kaczmarz, block_kaczmarz, cimmino_solve


class TestRowAction(unittest.TestCase):
    def test_consistent_convergence(self):
        rng = np.random.default_rng(11)
        A = rng.normal(size=(60, 15))
        x_true = rng.normal(size=15)
        b = A @ x_true
        for fn in [
            lambda: cyclic_kaczmarz(A, b, 1e-6, 150),
            lambda: randomized_kaczmarz(A, b, 1e-6, 150, seed=0),
            lambda: block_kaczmarz(A, b, 6, 1e-6, 150, seed=0),
        ]:
            x, _, _, ok = fn()
            self.assertTrue(ok)
            self.assertLess(np.linalg.norm(x - x_true), 1e-5)

    def test_cimmino_reduces_residual(self):
        rng = np.random.default_rng(12)
        A = rng.normal(size=(40, 10))
        b = A @ np.ones(10)
        _, _, hist, _ = cimmino_solve(A, b, 1.5, 1e-4, 50)
        self.assertLess(hist[-1], hist[0] * 0.2)


if __name__ == "__main__":
    unittest.main()
