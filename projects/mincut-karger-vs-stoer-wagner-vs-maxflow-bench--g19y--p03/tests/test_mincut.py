import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mincut_algos import (
    karger_mincut,
    karger_stein_mincut,
    make_planted_bridge_graph,
    repeated_maxflow_mincut,
    stoer_wagner,
)


class TestMinCutV2(unittest.TestCase):
    def test_exact_parity_disconnected_and_fractional_guards(self):
        rng = np.random.default_rng(19)
        W, true_cut = make_planted_bridge_graph(24, rng, dense=False)
        self.assertAlmostEqual(stoer_wagner(W), true_cut, places=6)
        self.assertAlmostEqual(repeated_maxflow_mincut(W), true_cut, places=6)
        ks = karger_stein_mincut(W, 4, np.random.default_rng(99))
        self.assertGreaterEqual(ks, true_cut - 1e-6)
        # Disconnected graph must return 0.0 without RecursionError
        disc = np.zeros((10, 10), dtype=np.float64)
        self.assertEqual(stoer_wagner(disc), 0.0)
        self.assertEqual(karger_mincut(disc, 2, np.random.default_rng(1)), 0.0)
        self.assertEqual(karger_stein_mincut(disc, 2, np.random.default_rng(1)), 0.0)
        # Fractional weight rejected by integer maxflow
        W_frac = np.array([[0.0, 0.5], [0.5, 0.0]])
        with self.assertRaises(ValueError):
            repeated_maxflow_mincut(W_frac)


if __name__ == "__main__":
    unittest.main()
