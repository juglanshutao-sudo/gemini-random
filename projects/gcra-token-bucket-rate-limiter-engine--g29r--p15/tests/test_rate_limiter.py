import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from rate_limiter import GCRALimiter, TokenBucketLimiter


class TestRateLimiters(unittest.TestCase):
    def test_burst_recovery_unsatisfiable_and_monotonic(self):
        gcra = GCRALimiter(rate_per_sec=2.0, burst=3.0)
        tb = TokenBucketLimiter(rate_per_sec=2.0, capacity=3.0)
        for lim in (gcra, tb):
            for _ in range(3):
                ok, retry = lim.allow("u1", 0.0)
                self.assertTrue(ok)
                self.assertEqual(retry, 0.0)
            ok, retry = lim.allow("u1", 0.0)
            self.assertFalse(ok)
            self.assertAlmostEqual(retry, 0.5, places=6)
            ok, retry = lim.allow("u1", 0.5)
            self.assertTrue(ok)
            # Unsatisfiable cost > burst/capacity returns (False, inf)
            ok_big, retry_big = lim.allow("u2", 0.0, cost=4.0)
            self.assertFalse(ok_big)
            self.assertTrue(math.isinf(retry_big))
            # Non-monotonic clock rejected
            with self.assertRaises(ValueError):
                lim.allow("u1", 0.1)
            # Bool rejected
            with self.assertRaises(ValueError):
                lim.allow("u3", 0.0, cost=True)


if __name__ == "__main__":
    unittest.main()
