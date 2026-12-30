import random
import unittest
from src.ordered_sets import SkipListSet, TreapSet, AVLSet


class TestOrderedSets(unittest.TestCase):
    def test_three_structures_equivalent_and_avl_balanced(self):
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
        self.assertGreater(av.rotations, 0)


if __name__ == "__main__":
    unittest.main()
