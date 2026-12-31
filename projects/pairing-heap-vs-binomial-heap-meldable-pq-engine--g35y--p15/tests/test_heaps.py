import random, unittest
from src.meldable_heaps import BinomialHeap, PairingHeap


class TestMeldableHeaps(unittest.TestCase):
    def test_sort_meld_decrease_key_and_invariants(self):
        rng = random.Random(99)
        vals1 = [rng.randint(1, 500) for _ in range(60)]
        vals2 = [rng.randint(1, 500) for _ in range(60)]
        p1, p2 = PairingHeap(), PairingHeap()
        b1, b2 = BinomialHeap(), BinomialHeap()
        pnodes = [p1.push(v, v) for v in vals1]
        bnodes = [b1.push(v, v) for v in vals1]
        for v in vals2:
            p2.push(v, v); b2.push(v, v)
        p1.meld(p2); b1.meld(b2)
        self.assertTrue(p1.verify_invariants())
        self.assertTrue(b1.verify_invariants())
        p1.decrease_key(pnodes[5], -100)
        b1.decrease_key(bnodes[5], -100)
        self.assertTrue(p1.verify_invariants())
        self.assertTrue(b1.verify_invariants())
        self.assertEqual(p1.pop_min()[0], -100)
        self.assertEqual(b1.pop_min()[0], -100)
        # Detached node decrease_key must raise ValueError
        with self.assertRaises(ValueError):
            p1.decrease_key(pnodes[5], -200)


if __name__ == "__main__":
    unittest.main()
