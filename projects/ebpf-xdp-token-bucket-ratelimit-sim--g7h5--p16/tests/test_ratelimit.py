import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ratelimit_sim import TokenBucket, GCRA, simulate_drr, run_demo

class TestRateLimit(unittest.TestCase):
    def test_exact_per_packet_equivalence_and_guards(self):
        out = run_demo()
        self.assertTrue(out["per_packet_exact_match"])
        self.assertGreater(out["drr"]["jains_fairness"], 0.99)
        # Out-of-order clock guard
        tb = TokenBucket(10.0, 2.0)
        self.assertTrue(tb.allow(10.0))
        self.assertTrue(tb.allow(5.0))
        self.assertEqual(tb.last_t, 10.0)
        with self.assertRaises(ValueError):
            GCRA(0, 5)
        with self.assertRaises(ValueError):
            simulate_drr({"a": [100]}, quantum=0)

if __name__ == "__main__":
    unittest.main()
