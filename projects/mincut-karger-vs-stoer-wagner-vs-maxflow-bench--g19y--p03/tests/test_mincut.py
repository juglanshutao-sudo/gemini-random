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


class TestMinCut(unittest.TestCase):
    def test_exact_parity_and_randomized_bound(self):
        rng = np.random.default_rng(19)
        W, true_cut = make_planted_bridge_graph(24, rng, dense=False)
        sw = stoer_wagner(W)
        mf = repeated_maxflow_mincut(W)
        self.assertAlmostEqual(sw, true_cut, places=6)
        self.assertAlmostEqual(mf, true_cut, places=6)
        ks = karger_stein_mincut(W, 4, np.random.default_rng(99))
        kg = karger_mincut(W, 15, np.random.default_rng(99))
        self.assertGreaterEqual(ks, true_cut - 1e-6)
        self.assertGreaterEqual(kg, true_cut - 1e-6)
        self.assertAlmostEqual(ks, true_cut, places=6)


if __name__ == "__main__":
    unittest.main()
