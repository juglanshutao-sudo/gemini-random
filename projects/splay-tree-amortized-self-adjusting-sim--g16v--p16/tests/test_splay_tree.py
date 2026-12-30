import random
import sys
import typing
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from splay_tree import SplayTree


def check_parent_invariants(root):
    if root is None:
        return True
    if root.parent is not None:
        return False
    stack = [root]
    while stack:
        n = stack.pop()
        if n.left is not None:
            if n.left.parent is not n:
                return False
            stack.append(n.left)
        if n.right is not None:
            if n.right.parent is not n:
                return False
            stack.append(n.right)
    return True


class TestSplayTree(unittest.TestCase):
    def test_insert_find_delete_bst_and_parent_invariants(self):
        # Verify typing annotations resolve cleanly (V2 Tuple import fix)
        hints = typing.get_type_hints(SplayTree.find)
        self.assertIn("return", hints)

        st = SplayTree()
        self.assertEqual(st.find(42), (False, 0))
        self.assertFalse(st.delete(42))

        rng = random.Random(42)
        keys = rng.sample(range(500), 80)
        for k in keys:
            st.insert(k)
        self.assertEqual(st.inorder(), sorted(keys))
        self.assertTrue(check_parent_invariants(st.root))
        for k in keys[:25]:
            self.assertTrue(st.delete(k))
            self.assertTrue(check_parent_invariants(st.root))
        self.assertEqual(st.inorder(), sorted(keys[25:]))
        self.assertGreater(st.stats()["rotations"], 0)

    def test_working_set_locality_low_depth(self):
        st = SplayTree()
        for k in range(256):
            st.insert(k)
        st.reset_stats()
        hot = [10, 20, 30, 40]
        depths = []
        for i in range(80):
            found, d = st.find(hot[i % len(hot)])
            self.assertTrue(found)
            if i >= 8:
                depths.append(d)
        self.assertLess(sum(depths) / len(depths), 4.5)
        self.assertGreater(st.stats()["zig"] + st.stats()["zig_zig"] + st.stats()["zig_zag"], 0)


if __name__ == "__main__":
    unittest.main()
