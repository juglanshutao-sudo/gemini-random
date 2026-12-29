import sys, pathlib, unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from optimizers import MatrixFactorizationProblem, newton_schulz_orthogonalize, run_adamw, run_muon, run_lbfgs


class TestOptimizers(unittest.TestCase):
    def test_newton_schulz_reduces_condition_number(self):
        rng = np.random.default_rng(0)
        U, _ = np.linalg.qr(rng.normal(size=(8, 4)))
        V, _ = np.linalg.qr(rng.normal(size=(4, 4)))
        G = (U * np.array([1.0, 0.3, 0.1, 0.05])) @ V.T
        O = newton_schulz_orthogonalize(G, steps=5)
        s_in = np.linalg.svd(G, compute_uv=False)
        s_out = np.linalg.svd(O, compute_uv=False)
        self.assertLess(s_out[0] / s_out[-1], (s_in[0] / s_in[-1]) * 0.25)

    def test_lbfgs_converges_fast(self):
        prob = MatrixFactorizationProblem(m=12, n=12, r=3, cond=50.0, seed=1)
        hist = run_lbfgs(prob, max_evals=120)
        self.assertLess(hist[-1][1], 1e-4)

    def test_muon_and_adamw_decrease_loss(self):
        prob = MatrixFactorizationProblem(m=12, n=12, r=3, cond=50.0, seed=2)
        h_a = run_adamw(prob, max_evals=80)
        h_m = run_muon(prob, max_evals=80)
        self.assertLess(h_a[-1][1], h_a[0][1] * 0.2)
        self.assertLess(h_m[-1][1], h_m[0][1] * 0.2)


if __name__ == "__main__":
    unittest.main()
