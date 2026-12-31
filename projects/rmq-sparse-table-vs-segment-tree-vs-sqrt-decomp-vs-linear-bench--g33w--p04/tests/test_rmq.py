import random
import unittest
from src.rmq import LinearRMQ, SqrtDecompRMQ, SegmentTreeRMQ, SparseTableRMQ


class TestRMQ(unittest.TestCase):
    def test_static_and_dynamic_agreement(self):
        rng = random.Random(42)
        arr = [rng.randint(-500, 500) for _ in range(127)]
        ds_list = [LinearRMQ(arr), SqrtDecompRMQ(arr), SegmentTreeRMQ(arr), SparseTableRMQ(arr)]
        for _ in range(100):
            if rng.random() < 0.2:
                idx, val = rng.randrange(len(arr)), rng.randint(-500, 500)
                for ds in ds_list:
                    ds.update(idx, val)
            else:
                a, b = rng.randrange(len(arr)), rng.randrange(len(arr))
                l, r = min(a, b), max(a, b)
                vals = [ds.query(l, r) for ds in ds_list]
                self.assertEqual(len(set(vals)), 1)


if __name__ == "__main__":
    unittest.main()
