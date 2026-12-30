import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from diffusion_2d import make_gmm_ring, sample_ddpm, sample_ddim, rbf_mmd2


class TestDiffusion2D(unittest.TestCase):
    def test_ddim_20_steps_converges_to_ring(self):
        means, s0 = make_gmm_ring()
        rng = np.random.default_rng(0)
        ref = means[rng.integers(0, len(means), size=400)] + rng.normal(0, s0, size=(400, 2))
        s_ddim = sample_ddim(400, 200, 20, "cosine", means, s0, eta=0.0, seed=42)
        s_ddpm = sample_ddpm(400, 100, "cosine", means, s0, seed=42)
        self.assertLess(rbf_mmd2(s_ddim, ref), 0.02)
        self.assertLess(rbf_mmd2(s_ddpm, ref), 0.02)

    def test_invalid_eta_raises(self):
        means, s0 = make_gmm_ring()
        with self.assertRaises(ValueError):
            sample_ddim(10, 50, 10, "cosine", means, s0, eta=1.5)


if __name__ == "__main__":
    unittest.main()
