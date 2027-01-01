import os, random, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from cartesian_rmq import CartesianTreeRMQ


class TestCartesianRMQ(unittest.TestCase):
    def test_exhaustive_rmq_and_invariants(self):
        rng = random.Random(4716)
        arr = [rng.randint(-50, 50) for _ in range(40)]
        ct = CartesianTreeRMQ(arr)
        self.assertTrue(ct.verify_invariants())
        for l in range(len(arr)):
            for r in range(l, len(arr)):
                idx = ct.rmq_index(l, r)
                self.assertEqual(arr[idx], min(arr[l:r + 1]))

    def test_r5_nan_and_euler_tamper_detection(self):
        with self.assertRaises(ValueError):
            CartesianTreeRMQ([1.0, float("nan"), 2.0])
        ct = CartesianTreeRMQ([5, 2, 8, 1, 9])
        self.assertTrue(ct.verify_invariants())
        ct.euler[0] = 0  # tamper with Euler root
        self.assertFalse(ct.verify_invariants())


if __name__ == "__main__":
    unittest.main()
