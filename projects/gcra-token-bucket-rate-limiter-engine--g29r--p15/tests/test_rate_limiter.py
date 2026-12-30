import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from rate_limiter import GCRALimiter, TokenBucketLimiter

class TestRateLimiters(unittest.TestCase):
    def test_gcra_and_token_bucket_burst_and_recovery(self):
        gcra = GCRALimiter(rate_per_sec=2.0, burst=3)
        tb = TokenBucketLimiter(rate_per_sec=2.0, capacity=3)
        # First 3 burst requests succeed at t=0
        for _ in range(3):
            self.assertTrue(gcra.allow("u1", 0.0)[0])
            self.assertTrue(tb.allow("u1", 0.0)[0])
        # 4th immediate request denied
        ok_g, wait_g = gcra.allow("u1", 0.0)
        ok_t, wait_t = tb.allow("u1", 0.0)
        self.assertFalse(ok_g); self.assertFalse(ok_t)
        self.assertAlmostEqual(wait_g, 0.5, places=6)
        self.assertAlmostEqual(wait_t, 0.5, places=6)
        # After 0.5s recovery, next request succeeds
        self.assertTrue(gcra.allow("u1", 0.5)[0])
        self.assertTrue(tb.allow("u1", 0.5)[0])

if __name__ == "__main__":
    unittest.main()
