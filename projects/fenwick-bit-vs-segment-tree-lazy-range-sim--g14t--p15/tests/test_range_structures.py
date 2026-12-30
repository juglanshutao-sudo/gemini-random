import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from range_structures import FenwickRangeTree, LazySegmentTree, SparseTableRMQ


class TestRangeStructures(unittest.TestCase):
    def test_empty_and_invalid_bounds(self):
        with self.assertRaises(ValueError):
            SparseTableRMQ([]).range_min(0, 0)
        bit = FenwickRangeTree([1.0, 2.0, 3.0])
        self.assertEqual(bit.range_sum(2, 1), 0.0)
        with self.assertRaises(ValueError):
            LazySegmentTree([]).range_min(0, 0)

    def test_stress_add_and_assign_parity(self):
        rng = random.Random(123)
        n = 60
        arr = [float(rng.randint(-50, 50)) for _ in range(n)]
        naive_bit = list(arr)
        naive_seg = list(arr)
        bit = FenwickRangeTree(arr)
        seg = LazySegmentTree(arr)
        st = SparseTableRMQ(arr)

        for _ in range(40):
            l, r = sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))
            self.assertEqual(st.range_min(l, r), min(arr[l : r + 1]))

        for step in range(120):
            l, r = sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))
            delta = float(rng.randint(-10, 10))
            for i in range(l, r + 1):
                naive_bit[i] += delta
            bit.range_add(l, r, delta)
            if step % 3 == 0:
                val = float(rng.randint(-20, 20))
                for i in range(l, r + 1):
                    naive_seg[i] = val
                seg.range_assign(l, r, val)
            else:
                for i in range(l, r + 1):
                    naive_seg[i] += delta
                seg.range_add(l, r, delta)
            ql, qr = sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))
            self.assertAlmostEqual(bit.range_sum(ql, qr), sum(naive_bit[ql : qr + 1]), places=6)
            self.assertAlmostEqual(seg.range_sum(ql, qr), sum(naive_seg[ql : qr + 1]), places=6)
            self.assertAlmostEqual(seg.range_min(ql, qr), min(naive_seg[ql : qr + 1]), places=6)
            self.assertAlmostEqual(seg.range_max(ql, qr), max(naive_seg[ql : qr + 1]), places=6)


if __name__ == "__main__":
    unittest.main()
