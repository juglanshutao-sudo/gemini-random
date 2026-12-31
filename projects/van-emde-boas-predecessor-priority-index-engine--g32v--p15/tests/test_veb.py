import bisect
import random
import unittest
from src.veb_tree import VEBTree


class TestVEBTree(unittest.TestCase):
    def test_differential_against_sorted_list(self):
        rng = random.Random(2026)
        veb = VEBTree(10)  # U = 1024
        ref = []
        for _ in range(800):
            op = rng.choice(["ins", "ins", "del", "succ", "pred", "mem"])
            x = rng.randrange(1024)
            if op == "ins":
                veb.insert(x)
                idx = bisect.bisect_left(ref, x)
                if idx == len(ref) or ref[idx] != x:
                    ref.insert(idx, x)
            elif op == "del":
                veb.delete(x)
                idx = bisect.bisect_left(ref, x)
                if idx < len(ref) and ref[idx] == x:
                    ref.pop(idx)
            elif op == "mem":
                idx = bisect.bisect_left(ref, x)
                self.assertEqual(veb.member(x), idx < len(ref) and ref[idx] == x)
            elif op == "succ":
                idx = bisect.bisect_right(ref, x)
                exp = ref[idx] if idx < len(ref) else None
                self.assertEqual(veb.successor(x), exp)
            elif op == "pred":
                idx = bisect.bisect_left(ref, x) - 1
                exp = ref[idx] if idx >= 0 else None
                self.assertEqual(veb.predecessor(x), exp)
            self.assertEqual(veb.min, ref[0] if ref else None)
            self.assertEqual(veb.max, ref[-1] if ref else None)


if __name__ == "__main__":
    unittest.main()
