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


def _assert_avl_invariants(tc: unittest.TestCase, node) -> tuple[int, float]:
    if node is None:
        return 0, float("-inf")
    hl, ml = _assert_avl_invariants(tc, node.left)
    hr, mr = _assert_avl_invariants(tc, node.right)
    tc.assertLessEqual(abs(hl - hr), 1)
    tc.assertEqual(node.height, 1 + max(hl, hr))
    tc.assertEqual(node.max_high, max(node.iv.high, ml, mr))
    return node.height, node.max_high


class TestIntervalTreeV2(unittest.TestCase):
    def test_insert_delete_and_avl_invariants(self):
        rng = random.Random(42)
        ivs = []
        tree = AugmentedIntervalTree()
        for i in range(150):
            a = rng.uniform(0, 100)
            iv = Interval(a, a + rng.uniform(0, 15), f"iv{i}")
            ivs.append(iv)
            tree.insert(iv)
        # Delete half of the intervals
        for iv in ivs[:75]:
            self.assertTrue(tree.delete(iv))
        alive = ivs[75:]
        self.assertEqual(len(tree), len(alive))
        _assert_avl_invariants(self, tree.root)
        for _ in range(30):
            qa = rng.uniform(0, 100)
            q = Interval(qa, qa + rng.uniform(0, 10))
            self.assertEqual(sorted(tree.query_overlap(q)), sorted([iv for iv in alive if iv.overlaps(q)]))

    def test_nan_rejection_and_empty_sweep(self):
        with self.assertRaises(ValueError):
            Interval(float("nan"), 1.0)
        self.assertEqual(sweep_line_max_overlap([]), (0, None))
        self.assertEqual(sweep_line_merge_union([Interval(0, 4), Interval(2, 6)]), [Interval(0, 6)])


if __name__ == "__main__":
    unittest.main()
