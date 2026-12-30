import random
import unittest
from src.ordered_sets import SkipListSet, TreapSet, AVLSet


class TestOrderedSetsV2(unittest.TestCase):
    def test_float_string_and_pred_succ_regression(self):
        # Regression for TreapSet.delete(key) on floats and strings
        for keys in ([1.0, 1.5, 2.0, 2.5], ["alpha", "beta", "delta", "gamma"]):
            for s in (SkipListSet(seed=1), TreapSet(seed=1), AVLSet()):
                for k in keys:
                    self.assertTrue(s.insert(k))
                self.assertTrue(s.delete(keys[0]))
                self.assertTrue(s.contains(keys[1]))
                self.assertEqual(s.size, len(keys) - 1)
                self.assertEqual(s.predecessor(keys[2]), keys[1])
                self.assertEqual(s.successor(keys[1]), keys[2])
                self.assertEqual(s.range_query(keys[3], keys[1]), [])

    def test_random_and_sequential_stress(self):
        rng = random.Random(123)
        sk, tr, av = SkipListSet(seed=1), TreapSet(seed=1), AVLSet()
        ref = set()
        for _ in range(300):
            k = rng.randint(0, 150)
            if rng.random() < 0.7:
                self.assertEqual(sk.insert(k), k not in ref)
                self.assertEqual(tr.insert(k), k not in ref)
                self.assertEqual(av.insert(k), k not in ref)
                ref.add(k)
            else:
                self.assertEqual(sk.delete(k), k in ref)
                self.assertEqual(tr.delete(k), k in ref)
                self.assertEqual(av.delete(k), k in ref)
                ref.discard(k)
        expected = sorted(x for x in ref if 30 <= x <= 110)
        self.assertEqual(sk.range_query(30, 110), expected)
        self.assertEqual(tr.range_query(30, 110), expected)
        self.assertEqual(av.range_query(30, 110), expected)
        self.assertTrue(av.verify_balance())


if __name__ == "__main__":
    unittest.main()
