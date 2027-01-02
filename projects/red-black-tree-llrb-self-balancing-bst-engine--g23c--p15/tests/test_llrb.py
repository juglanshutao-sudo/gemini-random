import unittest, sys, os, random, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from llrb_tree import LLRBTree

class TestLLRBV2(unittest.TestCase):
    def test_insert_delete_and_invariants_every_step(self):
        t = LLRBTree()
        keys = list(range(120))
        random.Random(42).shuffle(keys)
        for k in keys:
            t.put(k, k * 2)
        self.assertEqual(len(t), 120)
        self.assertLessEqual(t.height(), 2 * math.ceil(math.log2(121)))
        ok, _ = t.verify_invariants()
        self.assertTrue(ok)
        self.assertFalse(t.delete(9999))
        random.Random(99).shuffle(keys)
        for k in keys:
            self.assertTrue(t.delete(k))
            ok, _ = t.verify_invariants()
            self.assertTrue(ok)
        self.assertEqual(len(t), 0)

    def test_sorted_insert_balance(self):
        t = LLRBTree()
        for k in range(100):
            t.put(k, k)
        ok, _ = t.verify_invariants()
        self.assertTrue(ok)
        self.assertLessEqual(t.height(), 14)

if __name__ == "__main__":
    unittest.main()
