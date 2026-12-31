import random, unittest
from src.meldable_heaps import BinomialHeap, PairingHeap


class TestMeldableHeaps(unittest.TestCase):
    def test_sort_meld_and_decrease_key(self):
        rng = random.Random(99)
        vals1 = [rng.randint(1, 500) for _ in range(80)]
        vals2 = [rng.randint(1, 500) for _ in range(80)]
        p1, p2 = PairingHeap(), PairingHeap()
        b1, b2 = BinomialHeap(), BinomialHeap()
        nodes = [p1.push(v, v) for v in vals1]
        for v in vals2:
            p2.push(v, v)
        for v in vals1:
            b1.push(v, v)
        for v in vals2:
            b2.push(v, v)
        p1.meld(p2)
        b1.meld(b2)
        self.assertTrue(p1.verify_invariants())
        # Decrease key on one node in p1 and verify it pops first
        p1.decrease_key(nodes[5], -100)
        self.assertTrue(p1.verify_invariants())
        self.assertEqual(p1.pop_min()[0], -100)
        b_out = [b1.pop_min()[0] for _ in range(len(b1))]
        self.assertEqual(b_out, sorted(vals1 + vals2))


if __name__ == "__main__":
    unittest.main()
