import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from swim_sim import run_demo

class TestSWIM(unittest.TestCase):
    def test_converges_without_false_positives(self):
        out = run_demo()
        self.assertIsNotNone(out["converged_tick"])
        self.assertEqual(out["final"]["know_dead"], out["final"]["live_count"])
        self.assertEqual(out["final"]["false_positives"], 0)

if __name__ == "__main__":
    unittest.main()
