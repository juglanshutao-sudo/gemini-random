import unittest
from src.persistent_segtree import PersistentSegmentTree, RangeKthQuery


class TestPersistentSegTree(unittest.TestCase):
    def test_versioned_sums_and_kth(self):
        pst = PersistentSegmentTree([2, 5, 1, 8, 3])
        v1 = pst.add(0, 2, 10)
        v2 = pst.add(v1, 0, 4)
        self.assertEqual(pst.range_sum(0, 0, 4), 19)
        self.assertEqual(pst.range_sum(v1, 0, 4), 29)
        self.assertEqual(pst.range_sum(v2, 0, 2), 22)
        rk = RangeKthQuery([7, 2, 9, 1, 5, 3])
        self.assertEqual(rk.kth_smallest(0, 5, 3), 3)
        self.assertEqual(rk.kth_smallest(1, 4, 2), 2)

    def test_r5_bool_and_float_rejection(self):
        with self.assertRaises(TypeError):
            PersistentSegmentTree([True, 2])
        pst = PersistentSegmentTree([1, 2, 3])
        with self.assertRaises(TypeError):
            pst.add(0, 0, 1.9)
        with self.assertRaises(TypeError):
            pst.range_sum(0, False, True)
        rk = RangeKthQuery([3, 1, 2])
        with self.assertRaises(TypeError):
            rk.kth_smallest(0, 2, True)


if __name__ == "__main__":
    unittest.main()
