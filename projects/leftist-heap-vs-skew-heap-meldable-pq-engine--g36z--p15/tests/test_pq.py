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
            self.assertTrue(h1.verify_invariants())
            out = [h1.pop()[0] for _ in range(len(ref))]
            self.assertEqual(out, sorted(ref))
            self.assertTrue(h1.verify_invariants())

if __name__ == "__main__":
    unittest.main()
