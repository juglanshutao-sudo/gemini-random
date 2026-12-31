import unittest
import random
from src.rmq import LinearRMQ, SqrtDecompRMQ, SegmentTreeRMQ, SparseTableRMQ


class TestRMQV2(unittest.TestCase):
    def test_parity_with_updates_and_large_ints(self):
        rng = random.Random(42)
        arr = [rng.randint(-500, 500) for _ in range(128)]
        ds = [cls(arr) for cls in (LinearRMQ, SqrtDecompRMQ, SegmentTreeRMQ, SparseTableRMQ)]
        for _ in range(80):
            if rng.random() < 0.2:
                idx, val = rng.randrange(128), rng.randint(-500, 500)
                for d in ds:
                    d.update(idx, val)
            else:
                a, b = rng.randrange(128), rng.randrange(128)
                l, r = (a, b) if a <= b else (b, a)
                vals = [d.query(l, r) for d in ds]
                self.assertEqual(len(set(vals)), 1)

        # R2 regression: values > 10**18 must not be clobbered by sentinel
        big = [10**20, 2 * 10**20, 3 * 10**20]
        for cls in (LinearRMQ, SqrtDecompRMQ, SegmentTreeRMQ, SparseTableRMQ):
            self.assertEqual(cls(big).query(0, 2), 10**20)

    def test_empty_and_invalid_bounds(self):
        for cls in (LinearRMQ, SqrtDecompRMQ, SegmentTreeRMQ, SparseTableRMQ):
            with self.assertRaises(ValueError):
                cls([])
            d = cls([10, 20, 30])
            self.assertEqual(d.query(1, 1), 20)
            with self.assertRaises(ValueError):
                d.query(2, 1)
            with self.assertRaises(ValueError):
                d.query(-1, 1)
            with self.assertRaises(ValueError):
                d.query(0, 3)


if __name__ == "__main__":
    unittest.main()
