import unittest
from mcmc_lab import run_rwmh_2d, run_hmc_2d, compute_ess

class TestMcmcLab(unittest.TestCase):
    def test_samplers_produce_finite_samples_and_positive_ess(self):
        s_rw, acc_rw = run_rwmh_2d(1000, 0.3, 0.9, seed=1)
        s_hmc, acc_hmc = run_hmc_2d(1000, 0.15, 8, 0.9, seed=2)
        self.assertGreater(acc_rw, 0.05)
        self.assertGreater(acc_hmc, 0.3)
        self.assertGreater(compute_ess(s_hmc[:, 0]), 1.0)
