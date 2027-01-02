import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ica_solvers import (
    amari_error,
    fastica_deflation,
    fastica_symmetric,
    generate_sources,
    infomax_natural_grad,
    jade_ica,
    mean_sir_db,
    pca_baseline,
)


class TestICASolversV2(unittest.TestCase):
    def test_all_ica_variants_including_jade_and_edge_guards(self):
        rng = np.random.default_rng(123)
        for regime in ["super_gaussian", "sub_gaussian"]:
            S = generate_sources(regime, 1500, rng)
            A = np.array([[1.2, 0.4, -0.3, 0.2], [-0.5, 1.1, 0.3, -0.4], [0.3, -0.2, 1.3, 0.5], [-0.2, 0.6, -0.4, 1.0]])
            X = A @ S
            W0 = rng.standard_normal((4, 4))
            S_sym, W_sym = fastica_symmetric(X, W0)
            S_def, W_def = fastica_deflation(X, W0)
            S_jade, W_jade = jade_ica(X)
            S_inf, W_inf = infomax_natural_grad(X, W0)
            S_pca, _ = pca_baseline(X)
            self.assertLess(amari_error(W_sym, A), 0.15)
            self.assertLess(amari_error(W_def, A), 0.20)
            self.assertLess(amari_error(W_jade, A), 0.15)
            self.assertLess(amari_error(W_inf, A), 0.25)
            self.assertGreater(mean_sir_db(S, S_jade), mean_sir_db(S, S_pca) + 10.0)
        with self.assertRaises(ValueError):
            amari_error(np.ones((1, 1)), np.ones((1, 1)))


if __name__ == "__main__":
    unittest.main()
