import unittest, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from llrb_tree import LLRBTree
class TestLLRB(unittest.TestCase):
    def test_insert_order_and_black_height_invariants(self):
        t = LLRBTree()
        keys = list(range(200))
        random.Random(42).shuffle(keys)
        for k in keys:
            t.put(k, k * 10)
        ok, bh = t.verify_invariants()
        self.assertTrue(ok)
        self.assertGreater(bh, 0)
        self.assertEqual(len(t), 200)
        self.assertEqual(t.get(123), 1230)
if __name__ == "__main__": unittest.main()
