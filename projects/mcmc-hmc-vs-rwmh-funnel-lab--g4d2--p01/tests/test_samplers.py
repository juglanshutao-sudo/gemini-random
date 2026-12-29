import sys, pathlib, unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from samplers import CorrelatedBanana, CenteredNealFunnel, NonCenteredNealFunnel, run_rwmh, run_hmc, compute_ess, compute_rhat


class TestSamplers(unittest.TestCase):
    def test_gradients_finite_diff(self):
        for target in [CorrelatedBanana(), CenteredNealFunnel(4), NonCenteredNealFunnel(4)]:
            q = np.linspace(-0.5, 0.7, target.dim)
            _, grad = target.log_prob_and_grad(q)
            eps = 1e-6
            for i in range(target.dim):
                dq = np.zeros(target.dim)
                dq[i] = eps
                lp_p, _ = target.log_prob_and_grad(q + dq)
                lp_m, _ = target.log_prob_and_grad(q - dq)
                self.assertAlmostEqual(grad[i], (lp_p - lp_m) / (2 * eps), places=5)

    def test_noncentered_hmc_unbiased(self):
        t = NonCenteredNealFunnel(dim=4)
        out = run_hmc(t, n_samples=500, warmup=200, dual_averaging=True, seed=7)
        self.assertLess(abs(float(np.mean(out["samples"][:, 0]))), 0.7)
        self.assertEqual(out["divergences"], 0)
        self.assertGreater(compute_ess(out["samples"][:, 0]), 50.0)

    def test_rhat_converged_chains(self):
        t = NonCenteredNealFunnel(dim=3)
        chains = [run_hmc(t, n_samples=300, warmup=150, dual_averaging=True, seed=s)["samples"][:, 0] for s in range(3)]
        self.assertLess(compute_rhat(chains), 1.15)


if __name__ == "__main__":
    unittest.main()
