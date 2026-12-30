import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from maxcut_algos import cut_value, generate_graph, maxcut_exact, maxcut_greedy, maxcut_gw_sdp, maxcut_local_search


class TestMaxCut(unittest.TestCase):
    def test_approx_guarantees(self):
        W = generate_graph(12, "er", seed=5)
        opt, _ = maxcut_exact(W)
        for fn in (maxcut_greedy, lambda w: maxcut_local_search(w, seed=5, restarts=4), lambda w: maxcut_gw_sdp(w, seed=5)):
            val, x = fn(W)
            self.assertAlmostEqual(val, cut_value(W, x), places=10)
            self.assertGreaterEqual(val, 0.5 * opt - 1e-9)
            self.assertLessEqual(val, opt + 1e-9)


if __name__ == "__main__":
    unittest.main()
