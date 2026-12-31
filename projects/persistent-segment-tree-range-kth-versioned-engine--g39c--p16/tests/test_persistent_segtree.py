import random, unittest
from src.persistent_segtree import PersistentSegmentTree, SubarrayKthOrderTree


class TestPersistentSegTree(unittest.TestCase):
    def test_versioned_range_sum(self):
        pst = PersistentSegmentTree([1, 2, 3, 4, 5])
        v1 = pst.add(0, 2, 10)   # [1, 2, 13, 4, 5]
        v2 = pst.add(0, 4, -5)   # [1, 2, 3, 4, 0]
        self.assertEqual(pst.range_sum(0, 0, 4), 15)
        self.assertEqual(pst.range_sum(v1, 1, 3), 19)
        self.assertEqual(pst.range_sum(v2, 0, 4), 10)

    def test_chairman_kth_smallest(self):
        rng = random.Random(99)
        arr = [rng.randint(-50, 50) for _ in range(40)]
        tree = SubarrayKthOrderTree(arr)
        for l, r in [(0, 39), (5, 18), (12, 12), (20, 35)]:
            sub = sorted(arr[l : r + 1])
            for k in (1, len(sub) // 2 + 1, len(sub)):
                self.assertEqual(tree.kth_smallest(l, r, k), sub[k - 1])
