import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from swim_sim import SWIMCluster, run_demo

class TestSWIM(unittest.TestCase):
    def test_converges_without_false_positives_and_refutes_high_loss(self):
        out = run_demo()
        self.assertIsNotNone(out["converged_tick"])
        self.assertEqual(out["final"]["know_dead"], out["final"]["live_count"])
        self.assertEqual(out["final"]["false_positives"], 0)
        # Higher packet loss (0.20) with self-refutation stays clean
        c = SWIMCluster(n_nodes=16, k_indirect=3, suspect_ticks=5, loss_rate=0.20, seed=9)
        c.kill_node(0)
        for _ in range(45):
            c.step()
        st = c.detection_stats(0)
        self.assertEqual(st["know_dead"], st["live_count"])
        self.assertEqual(st["false_positives"], 0)

if __name__ == "__main__":
    unittest.main()
