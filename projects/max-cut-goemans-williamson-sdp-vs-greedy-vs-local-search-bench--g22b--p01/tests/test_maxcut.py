import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from maxcut_algos import generate_graph, cut_value, maxcut_exact, maxcut_greedy, maxcut_local_search, maxcut_gw_sdp

class TestMaxCutV2(unittest.TestCase):
    def test_empty_and_singleton_graphs(self):
        for n in (0, 1):
            W = np.zeros((n, n))
            self.assertEqual(maxcut_exact(W)[0], 0.0)
            self.assertEqual(maxcut_local_search(W)[0], 0.0)
            self.assertEqual(maxcut_gw_sdp(W)["best_val"], 0.0)

    def test_symmetry_and_diag_safety(self):
        W = generate_graph(12, "weighted_er", seed=3)
        val, x = maxcut_local_search(W, restarts=4, seed=9)
        self.assertAlmostEqual(cut_value(W, x), cut_value(W, -x))
        # Non-zero diagonal must not affect flip gain optimality
        W_diag = W + np.diag(np.arange(12, dtype=float) * 3.0)
        _, xd = maxcut_local_search(W_diag, restarts=4, seed=9)
        gains = xd * (W_diag @ xd) - np.diag(W_diag)
        self.assertLessEqual(float(np.max(gains)), 1e-9)

    def test_gw_sdp_beats_or_matches_bound(self):
        W = generate_graph(12, "er", seed=7)
        opt, _ = maxcut_exact(W)
        gw = maxcut_gw_sdp(W, rank=8, iters=150, n_rounds=32, seed=42)
        self.assertGreaterEqual(gw["best_val"] / opt, 0.878)
        self.assertGreaterEqual(gw["sdp_val"], gw["best_val"] - 1e-6)

if __name__ == "__main__":
    unittest.main()
