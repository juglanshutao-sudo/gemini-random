import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from diffusion_2d import make_gmm_ring, sample_ddpm, sample_ddim, rbf_mmd2


class TestDiffusion2DV2(unittest.TestCase):
    def test_ddim_and_ddpm_low_mmd(self):
        means, s0 = make_gmm_ring()
        rng = np.random.default_rng(42)
        ref = means[rng.integers(0, len(means), size=300)] + rng.normal(0, s0, size=(300, 2))
        ddim = sample_ddim(300, 200, 20, "cosine", means, s0, eta=0.0, seed=7)
        ddpm = sample_ddpm(300, 100, "cosine", means, s0, seed=7)
        self.assertLess(rbf_mmd2(ddim, ref), 0.05)
        self.assertLess(rbf_mmd2(ddpm, ref), 0.05)

    def test_parameter_guards(self):
        means, s0 = make_gmm_ring()
        with self.assertRaises(ValueError):
            make_gmm_ring(k=0)
        with self.assertRaises(ValueError):
            make_gmm_ring(sigma=0.0)
        with self.assertRaises(ValueError):
            sample_ddim(10, 50, 0, "cosine", means, s0)
        with self.assertRaises(ValueError):
            sample_ddim(10, 50, 60, "cosine", means, s0)
        with self.assertRaises(ValueError):
            sample_ddpm(0, 50, "cosine", means, s0)
        with self.assertRaises(ValueError):
            sample_ddpm(10, 50, "cosine", means, -0.1)
        with self.assertRaises(ValueError):
            rbf_mmd2(means, means, sigma=0.0)


if __name__ == "__main__":
    unittest.main()
