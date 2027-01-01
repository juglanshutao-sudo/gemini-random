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

    def test_monotone_large_array_and_bounds(self):
        arr = list(range(2000, 0, -1))
        ct = CartesianTreeRMQ(arr)
        self.assertTrue(ct.verify_invariants())
        self.assertEqual(ct.rmq_value(10, 1500), arr[1500])
        with self.assertRaises(IndexError):
            ct.rmq_index(5, 3)


if __name__ == "__main__":
    unittest.main()
