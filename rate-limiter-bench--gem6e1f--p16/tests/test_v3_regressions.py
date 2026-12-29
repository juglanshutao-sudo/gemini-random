import unittest
from rate_limiters import TokenBucket, FixedWindowLimiter, SlidingWindowLogLimiter, LeakyBucketLimiter

class TestRateLimitersV3(unittest.TestCase):
    def test_negative_cost_and_out_of_order_timestamps_rejected(self):
        tb = TokenBucket(5, 1, start_time=10.0)
        with self.assertRaises(ValueError):
            tb.allow(10.0, cost=-1.0)
        with self.assertRaises(ValueError):
            tb.allow(9.0, cost=1.0)

        lb = LeakyBucketLimiter(5, 1, start_time=10.0)
        with self.assertRaises(ValueError):
            lb.allow(10.0, cost=0.0)
        with self.assertRaises(ValueError):
            lb.allow(9.5, cost=1.0)

        fw = FixedWindowLimiter(2, 10.0)
        self.assertTrue(fw.allow(15.0))
        with self.assertRaises(ValueError):
            fw.allow(5.0)

        sw = SlidingWindowLogLimiter(2, 10.0)
        self.assertTrue(sw.allow(15.0))
        with self.assertRaises(ValueError):
            sw.allow(12.0)

if __name__ == "__main__":
    unittest.main()
