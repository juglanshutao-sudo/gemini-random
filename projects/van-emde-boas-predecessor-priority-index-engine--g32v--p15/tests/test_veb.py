import bisect
import random
import unittest
from src.veb_tree import VEBTree


class TestVEBTree(unittest.TestCase):
    def test_differential_against_sorted_list_and_size(self):
        rng = random.Random(2026)
        veb = VEBTree(10)
        ref = []
        for _ in range(900):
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
                self.assertEqual(x in veb, idx < len(ref) and ref[idx] == x)
            elif op == "succ":
                idx = bisect.bisect_right(ref, x)
                self.assertEqual(veb.successor(x), ref[idx] if idx < len(ref) else None)
            elif op == "pred":
                idx = bisect.bisect_left(ref, x) - 1
                self.assertEqual(veb.predecessor(x), ref[idx] if idx >= 0 else None)
            self.assertEqual(len(veb), len(ref))
            self.assertEqual(veb.min, ref[0] if ref else None)
            self.assertEqual(veb.max, ref[-1] if ref else None)

        # Drain via pop_min and verify summary cleanup
        drained = []
        while len(veb) > 0:
            drained.append(veb.pop_min())
        self.assertEqual(drained, ref)
        self.assertIsNone(veb.summary)

    def test_type_and_bounds_validation_and_bits1(self):
        v1 = VEBTree(1)
        v1.insert(0)
        v1.insert(1)
        self.assertEqual(v1.pop_max(), 1)
        self.assertEqual(v1.pop_min(), 0)
        with self.assertRaises(TypeError):
            v1.insert(True)
        with self.assertRaises(ValueError):
            v1.successor(5)


if __name__ == "__main__":
    unittest.main()
