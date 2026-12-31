import random, unittest
from src.meldable_pq import LeftistHeap, SkewHeap

class TestMeldablePQ(unittest.TestCase):
    def test_differential_against_sorted(self):
        rng = random.Random(99)
        for cls in (LeftistHeap, SkewHeap):
            h1, h2 = cls(), cls()
            ref = []
            for _ in range(80):
                k = rng.randint(-50, 50)
                h1.push(k, k); ref.append(k)
            for _ in range(60):
                k = rng.randint(-50, 50)
                h2.push(k, k); ref.append(k)
            h1.meld(h2)
            self.assertEqual(len(h2), 0)
            self.assertEqual(h1.peek()[0], min(ref))
            self.assertTrue(h1.verify_invariants())
            out = [h1.pop()[0] for _ in range(len(ref))]
            self.assertEqual(out, sorted(ref))
            self.assertTrue(h1.verify_invariants())

    def test_deep_spine_no_recursion_error_and_type_guard(self):
        sh = SkewHeap()
        for i in range(1500, 0, -1):
            sh.push(i, i)
        self.assertTrue(sh.verify_invariants())
        self.assertEqual(sh.peek()[0], 1)
        lh = LeftistHeap()
        with self.assertRaises(TypeError):
            lh.meld(sh)

if __name__ == "__main__":
    unittest.main()
