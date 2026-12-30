import random
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bitmap_sim import RoaringBitmap, WAHBitmap


class TestBitmapSim(unittest.TestCase):
    def test_roaring_all_three_container_types_and_set_algebra(self):
        rng = random.Random(42)
        # Run container (chunk 0), dense bitset container (chunk 1), sparse array (chunk 2)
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
        summary = ra.container_summary()
        self.assertEqual(summary["run"], 1)
        self.assertEqual(summary["bitset"], 1)
        self.assertEqual(summary["array"], 1)

        sa, sb = set(a_vals), set(b_vals)
        self.assertEqual(ra.union(rb, optimize_runs=True).to_set(), sa | sb)
        self.assertEqual(ra.intersection(rb, optimize_runs=True).to_set(), sa & sb)
        self.assertEqual(ra.difference(rb, optimize_runs=True).to_set(), sa - sb)

    def test_wah_roundtrip_and_compression(self):
        vals = list(range(0, 5000)) + [200000, 200001, 200002]
        wah = WAHBitmap.from_values(vals)
        self.assertEqual(wah.to_set(), set(vals))
        self.assertLess(wah.byte_size(), 64)


if __name__ == "__main__":
    unittest.main()
