import unittest
import numpy as np
from src.toeplitz_solvers import SOLVERS, generate_spd_toeplitz, toeplitz_matvec_fft


class TestToeplitzSolvers(unittest.TestCase):
    def test_all_solvers_match_ground_truth(self):
        for decay in ("kac_murdock", "algebraic"):
            c, b, x_true = generate_spd_toeplitz(128, decay=decay, rho=0.85, seed=9)
            for name, fn in SOLVERS:
                x = fn(c, b)
                err = np.linalg.norm(x - x_true) / np.linalg.norm(x_true)
                res = np.linalg.norm(toeplitz_matvec_fft(c, x) - b) / np.linalg.norm(b)
                self.assertLess(err, 1e-8, f"{name} ({decay}) error={err}")
                self.assertLess(res, 1e-9, f"{name} ({decay}) res={res}")

    def test_scale_invariance_small_magnitude(self):
        c, b, x_true = generate_spd_toeplitz(65, decay="kac_murdock", rho=0.8, seed=3)
        scale = 1e-9
        for name, fn in SOLVERS:
            x = fn(c * scale, b * scale)
            err = np.linalg.norm(x - x_true) / np.linalg.norm(x_true)
            self.assertLess(err, 1e-8, f"{name} failed scale invariance: {err}")


if __name__ == "__main__":
    unittest.main()
