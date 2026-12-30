import random
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bitmap_sim import RoaringBitmap, WAHBitmap


class TestBitmapSimV2(unittest.TestCase):
    def test_roaring_native_kernels_and_set_algebra(self):
        rng = random.Random(42)
        a_vals = (
            list(range(100, 10000))
            + [(1 << 16) | (i * 2) for i in range(5000)]
            + [(2 << 16) | rng.randint(0, 65000) for _ in range(200)]
        )
        b_vals = (
            list(range(5000, 15000))
            + [(1 << 16) | (i * 3) for i in range(4000)]
            + [(2 << 16) | rng.randint(0, 65000) for _ in range(200)]
        )
        ra = RoaringBitmap(a_vals, optimize_runs=True)
        rb = RoaringBitmap(b_vals, optimize_runs=True)
        self.assertEqual(ra.container_summary(), {"array": 1, "bitset": 1, "run": 1})
        sa, sb = set(a_vals), set(b_vals)
        self.assertEqual(ra.union(rb, optimize_runs=True).to_set(), sa | sb)
        self.assertEqual(ra.intersection(rb, optimize_runs=True).to_set(), sa & sb)
        self.assertEqual(ra.difference(rb, optimize_runs=True).to_set(), sa - sb)

    def test_wah_set_ops_and_uint32_validation(self):
        a = list(range(0, 200)) + [5000, 5001]
        b = list(range(100, 300)) + [5001, 5002]
        wa, wb = WAHBitmap.from_values(a), WAHBitmap.from_values(b)
        self.assertEqual(wa.union(wb).to_set(), set(a) | set(b))
        self.assertEqual(wa.intersection(wb).to_set(), set(a) & set(b))
        self.assertEqual(wa.difference(wb).to_set(), set(a) - set(b))
        with self.assertRaises(ValueError):
            WAHBitmap.from_values([-1])


if __name__ == "__main__":
    unittest.main()
