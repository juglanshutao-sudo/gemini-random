import random
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from interval_tree import (
    AugmentedIntervalTree,
    Interval,
    sweep_line_max_overlap,
    sweep_line_merge_union,
)


class TestIntervalTree(unittest.TestCase):
    def test_randomized_overlap_matches_bruteforce(self):
        rng = random.Random(42)
        ivs = []
        tree = AugmentedIntervalTree()
        for i in range(200):
            a = rng.uniform(0, 100)
            b = a + rng.uniform(0, 15)
            iv = Interval(a, b, f"iv{i}")
            ivs.append(iv)
            tree.insert(iv)
        for _ in range(50):
            qa = rng.uniform(0, 100)
            qb = qa + rng.uniform(0, 10)
            q = Interval(qa, qb)
            got = sorted(tree.query_overlap(q))
            exp = sorted([iv for iv in ivs if iv.overlaps(q)])
            self.assertEqual(got, exp)

    def test_sweep_line_depth_and_union(self):
        ivs = [Interval(0, 4), Interval(2, 6), Interval(3, 5), Interval(10, 12)]
        depth, x = sweep_line_max_overlap(ivs)
        self.assertEqual(depth, 3)
        self.assertEqual(x, 3)
        merged = sweep_line_merge_union(ivs)
        self.assertEqual(merged, [Interval(0, 6), Interval(10, 12)])


if __name__ == "__main__":
    unittest.main()
