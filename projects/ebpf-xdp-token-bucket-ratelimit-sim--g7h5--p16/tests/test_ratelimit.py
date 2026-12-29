import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ratelimit_sim import run_demo

class TestRateLimit(unittest.TestCase):
    def test_tb_gcra_equivalence_and_drr_fairness(self):
        out = run_demo()
        self.assertEqual(out["token_bucket_allowed"], out["gcra_allowed"])
        self.assertGreater(out["drr"]["jains_fairness"], 0.99)

if __name__ == "__main__":
    unittest.main()
