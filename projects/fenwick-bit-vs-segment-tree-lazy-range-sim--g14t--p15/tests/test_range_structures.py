import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from range_structures import FenwickRangeTree, LazySegmentTree, SparseTableRMQ


class TestRangeStructures(unittest.TestCase):
    def test_stress_parity_against_naive(self):
        rng = random.Random(123)
        n = 60
        arr = [float(rng.randint(-50, 50)) for _ in range(n)]
        naive = list(arr)
        bit = FenwickRangeTree(arr)
        seg = LazySegmentTree(arr)
        st = SparseTableRMQ(arr)

        # Static RMQ check
        for _ in range(50):
            l, r = sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))
            self.assertEqual(st.range_min(l, r), min(arr[l : r + 1]))

        # Dynamic range-add / range-sum / range-min check
        for _ in range(120):
            l, r = sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))
            delta = float(rng.randint(-10, 10))
            for i in range(l, r + 1):
                naive[i] += delta
            bit.range_add(l, r, delta)
            seg.range_add(l, r, delta)
            ql, qr = sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))
            self.assertAlmostEqual(bit.range_sum(ql, qr), sum(naive[ql : qr + 1]), places=6)
            self.assertAlmostEqual(seg.range_sum(ql, qr), sum(naive[ql : qr + 1]), places=6)
            self.assertAlmostEqual(seg.range_min(ql, qr), min(naive[ql : qr + 1]), places=6)


if __name__ == "__main__":
    unittest.main()
