import sys
from pathlib import Path
import random
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from splay_tree import SplayTree


class TestSplayTree(unittest.TestCase):
    def test_insert_find_delete_bst_invariant(self):
        st = SplayTree()
        ref = set()
        rng = random.Random(42)
        for _ in range(250):
            k = rng.randrange(0, 120)
            op = rng.choice(["ins", "ins", "find", "del"])
            if op == "ins":
                self.assertEqual(st.insert(k), k not in ref)
                ref.add(k)
            elif op == "find":
                found, _ = st.find(k)
                self.assertEqual(found, k in ref)
            else:
                self.assertEqual(st.delete(k), k in ref)
                ref.discard(k)
            self.assertEqual(st.inorder(), sorted(ref))
            self.assertEqual(st.size, len(ref))

    def test_working_set_locality_low_depth(self):
        st = SplayTree()
        for k in range(500):
            st.insert(k)
        # Repeatedly query small hot set [10, 11, 12] -> amortized steps near O(log 3)
        hot = [10, 11, 12]
        for k in hot:
            st.find(k)
        steps = [st.find(hot[i % 3])[1] for i in range(60)]
        self.assertLess(sum(steps) / len(steps), 3.0)


if __name__ == "__main__":
    unittest.main()
