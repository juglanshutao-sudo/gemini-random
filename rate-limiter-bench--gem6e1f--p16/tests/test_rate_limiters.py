import unittest
from rate_limiters import FixedWindowLimiter, LeakyBucketLimiter, SlidingWindowLogLimiter, TokenBucket


class TestRateLimiters(unittest.TestCase):
    def test_boundary_burst_fixed_vs_sliding_window(self):
        # 10 req/sec limit: 10 reqs at t=0.95s and 10 reqs at t=1.05s (20 reqs in 0.1s!)
        fw = FixedWindowLimiter(limit=10, window_sec=1.0)
        sw = SlidingWindowLogLimiter(limit=10, window_sec=1.0)
        fw_allowed = sum(fw.allow(0.95) for _ in range(10)) + sum(fw.allow(1.05) for _ in range(10))
        sw_allowed = sum(sw.allow(0.95) for _ in range(10)) + sum(sw.allow(1.05) for _ in range(10))
        # Fixed window suffers classic 2x boundary burst (20); Sliding window strictly enforces 10
        self.assertEqual(fw_allowed, 20)
        self.assertEqual(sw_allowed, 10)

    def test_token_and_leaky_bucket_steady_rate(self):
        tb = TokenBucket(capacity=5, refill_per_sec=2.0, start_time=0.0)
        lb = LeakyBucketLimiter(capacity=5, leak_per_sec=2.0, start_time=0.0)
        # Immediate burst of 5 succeeds, 6th fails
        self.assertEqual(sum(tb.allow(0.0) for _ in range(6)), 5)
        self.assertEqual(sum(lb.allow(0.0) for _ in range(6)), 5)
        # After 1.5s, 3 tokens refill / 3 water leaks
        self.assertEqual(sum(tb.allow(1.5) for _ in range(5)), 3)
        self.assertEqual(sum(lb.allow(1.5) for _ in range(5)), 3)


if __name__ == "__main__":
    unittest.main()
