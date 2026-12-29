import sys, pathlib, unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from optimizers import (
    MatrixFactorizationProblem, newton_schulz_orthogonalize,
    run_sgd_momentum, run_adamw, run_muon, run_lbfgs
)


class TestOptimizersV2(unittest.TestCase):
    def test_newton_schulz_zero_and_rectangular(self):
        self.assertTrue(np.allclose(newton_schulz_orthogonalize(np.zeros((4, 4))), 0.0))
        rng = np.random.default_rng(0)
        for shape in [(12, 4), (4, 12)]:
            G = rng.normal(size=shape)
            O = newton_schulz_orthogonalize(G, steps=5)
            self.assertEqual(O.shape, shape)
            self.assertTrue(np.all(np.isfinite(O)))

    def test_all_four_optimizers_converge_and_cosine_muon_no_floor(self):
        prob = MatrixFactorizationProblem(m=12, n=12, r=3, cond=50.0, seed=2)
        h_s = run_sgd_momentum(prob, max_evals=120)
        h_a = run_adamw(prob, max_evals=120)
        h_m = run_muon(prob, max_evals=120)
        h_l = run_lbfgs(prob, max_evals=120)
        self.assertLess(h_s[-1][1] / h_s[0][1], 0.05)
        self.assertLess(h_a[-1][1] / h_a[0][1], 0.01)
        self.assertLess(h_m[-1][1] / h_m[0][1], 0.01)
        self.assertLess(h_l[-1][1] / h_l[0][1], 1e-4)

    def test_lbfgs_saddle_zero_init_safe(self):
        prob = MatrixFactorizationProblem(m=8, n=8, r=2, cond=10.0, seed=1)
        prob.U0 = np.zeros_like(prob.U0)
        prob.V0 = np.zeros_like(prob.V0)
        hist = run_lbfgs(prob, max_evals=50)
        self.assertTrue(all(np.isfinite(l) for _, l in hist))


if __name__ == "__main__":
    unittest.main()
