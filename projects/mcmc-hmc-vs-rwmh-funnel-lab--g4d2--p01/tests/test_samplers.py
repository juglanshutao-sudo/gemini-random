import sys, pathlib, unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from samplers import (
    TargetDistribution, CorrelatedBanana, CenteredNealFunnel, NonCenteredNealFunnel,
    run_rwmh, run_hmc, compute_ess, compute_rhat
)


class JumpTarget(TargetDistribution):
    name = "jump"
    dim = 1
    def log_prob_and_grad(self, q):
        # Produces large negative dH in [-900, -750] to test overflow-safe exp
        return (800.0 if q[0] > 0 else 0.0), np.array([0.0])


class TestSamplersV2(unittest.TestCase):
    def test_gradients_finite_diff_including_large_y(self):
        for target in [CorrelatedBanana(), CenteredNealFunnel(4), NonCenteredNealFunnel(4)]:
            q = np.linspace(-0.5, 0.7, target.dim)
            _, grad = target.log_prob_and_grad(q)
            eps = 1e-6
            for i in range(target.dim):
                dq = np.zeros(target.dim); dq[i] = eps
                lp_p, _ = target.log_prob_and_grad(q + dq)
                lp_m, _ = target.log_prob_and_grad(q - dq)
                self.assertAlmostEqual(grad[i], (lp_p - lp_m) / (2 * eps), places=5)

    def test_hmc_no_overflow_on_large_negative_dH(self):
        out = run_hmc(JumpTarget(), n_samples=20, warmup=5, step_size=1.0, n_leapfrog=2, seed=0)
        self.assertEqual(len(out["samples"]), 20)

    def test_rhat_rejects_unequal_lengths_and_detects_bimodal(self):
        with self.assertRaises(ValueError):
            compute_rhat([np.zeros(20), np.zeros(40)])
        self.assertGreater(compute_rhat([np.zeros(50) + np.random.default_rng(1).normal(0, 0.1, 50),
                                         np.ones(50) * 5.0 + np.random.default_rng(2).normal(0, 0.1, 50)]), 1.5)
        self.assertEqual(compute_ess(np.ones(50)), 1.0)

    def test_noncentered_hmc_mean_and_variance(self):
        t = NonCenteredNealFunnel(dim=4)
        out = run_hmc(t, n_samples=600, warmup=200, dual_averaging=True, seed=7)
        y = out["samples"][:, 0]
        self.assertLess(abs(float(np.mean(y))), 0.6)
        self.assertAlmostEqual(float(np.std(y)), 3.0, delta=0.6)
        self.assertEqual(out["divergences"], 0)


if __name__ == "__main__":
    unittest.main()
