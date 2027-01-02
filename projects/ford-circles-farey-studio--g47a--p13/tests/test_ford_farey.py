import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ford_farey_engine import farey_sequence, ford_circles, verify_farey_tangency


class TestFordFarey(unittest.TestCase):
    def test_farey_f5_and_tangency(self):
        seq = farey_sequence(5)
        self.assertEqual(len(seq), 11)
        self.assertEqual(seq[0], (0, 1))
        self.assertEqual(seq[-1], (1, 1))
        for (p1, q1), (p2, q2) in zip(seq, seq[1:]):
            self.assertTrue(verify_farey_tangency(p1, q1, p2, q2))

    def test_ford_circle_geometry(self):
        cs = ford_circles(4)
        half = [c for c in cs if c["p"] == 1 and c["q"] == 2][0]
        self.assertAlmostEqual(half["cx"], 0.5)
        self.assertAlmostEqual(half["r"], 0.125)


if __name__ == "__main__":
    unittest.main()
